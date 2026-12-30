package nu.create;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * 기계 한 대의 상태. 칸: 0 견본, 1~9 재료, 10~18 결과.
 * 정련기는 재료 칸에서 구울 수 있는 것을 하나씩 굽는다. 가공기·조립 공장은 견본 아이템을 결과로 내는 제작법을 찾아,
 * 재료 칸에 필요한 재료가 다 있으면 (모양과 관계없이) 꺼내 쓰고 결과를 만든다. 견본은 줄지 않는다.
 */
public class MachineBlockEntity extends BlockEntity implements MenuProvider {
    public static final int TEMPLATE = 0, IN = 1, OUT = 10, N = 9, SIZE = 19;
    /** 화면에 보이는 상태 */
    public static final int IDLE = 0, WORKING = 1, NEED = 2, FULL = 3, PAUSED = 4, NO_TEMPLATE = 5;

    final ItemStackHandler items = new ItemStackHandler(SIZE) {
        @Override
        public boolean isItemValid(int slot, ItemStack st) {
            if (slot == TEMPLATE) return kind().template && templateOk(st);
            if (slot < OUT) return accepts(st);
            return false;      // 결과 칸에는 기계만 넣는다
        }

        @Override
        public int getSlotLimit(int slot) {
            return slot == TEMPLATE ? 1 : 64;
        }

        @Override
        protected void onContentsChanged(int slot) {
            if (slot == TEMPLATE) cache = null;
            setChanged();
        }
    };
    /** 깔때기·호퍼·Create 가 보는 칸: 재료 칸에는 넣기만, 결과 칸에서는 빼기만 (견본은 보이지 않는다) */
    private final IItemHandler automation = new IItemHandler() {
        public int getSlots() {
            return 2 * N;
        }

        public ItemStack getStackInSlot(int i) {
            return items.getStackInSlot(i < N ? IN + i : OUT + i - N);
        }

        public ItemStack insertItem(int i, ItemStack st, boolean sim) {
            return i < N ? items.insertItem(IN + i, st, sim) : st;
        }

        public ItemStack extractItem(int i, int n, boolean sim) {
            return i < N ? ItemStack.EMPTY : items.extractItem(OUT + i - N, n, sim);
        }

        public int getSlotLimit(int i) {
            return 64;
        }

        public boolean isItemValid(int i, ItemStack st) {
            return i < N && items.isItemValid(IN + i, st);
        }
    };
    int progress, status;
    private Item cacheFor;
    private List<RecipeHolder<CraftingRecipe>> cache;
    final ContainerData data = new ContainerData() {
        public int get(int i) {
            return switch (i) {
                case 0 -> progress;
                case 1 -> kind().time;
                default -> status;
            };
        }

        public void set(int i, int v) {}

        public int getCount() {
            return 3;
        }
    };

    public MachineBlockEntity(BlockPos pos, BlockState s) {
        super(NuMachines.BE.get(), pos, s);
    }

    public NuMachines.Kind kind() {
        return getBlockState().getBlock() instanceof MachineBlock b ? b.kind : NuMachines.Kind.FABRICATOR;
    }

    IItemHandler automation() {
        return automation;
    }

    // ---------- 무엇을 받는가 ----------
    boolean templateOk(ItemStack st) {
        if (st.isEmpty()) return true;
        if (kind() == NuMachines.Kind.ASSEMBLER) return st.getItem() instanceof UnitItem;
        return !(st.getItem() instanceof UnitItem) && !recipes(st.getItem()).isEmpty();
    }

    private boolean accepts(ItemStack st) {
        if (level == null) return true;
        if (kind() == NuMachines.Kind.REFINERY)
            return level.getRecipeManager().getRecipeFor(RecipeType.SMELTING, new SingleRecipeInput(st), level).isPresent();
        ItemStack t = items.getStackInSlot(TEMPLATE);
        if (t.isEmpty()) return false;
        for (RecipeHolder<CraftingRecipe> r : recipes(t.getItem()))
            for (Ingredient ing : r.value().getIngredients()) if (!ing.isEmpty() && ing.test(st)) return true;
        return false;
    }

    private List<RecipeHolder<CraftingRecipe>> recipes(Item item) {
        if (level == null) return List.of();
        if (cache != null && cacheFor == item) return cache;
        List<RecipeHolder<CraftingRecipe>> l = new ArrayList<>();
        for (RecipeHolder<CraftingRecipe> r : level.getRecipeManager().getAllRecipesFor(RecipeType.CRAFTING)) {
            ItemStack res = r.value().getResultItem(level.registryAccess());
            if (!res.isEmpty() && res.is(item) && !r.value().getIngredients().stream().allMatch(Ingredient::isEmpty)) l.add(r);
        }
        cacheFor = item;
        return cache = l;
    }

    // ---------- 일하기 ----------
    /** 이번에 만들 것: 재료 칸마다 쓸 개수와 나올 것들 */
    private record Plan(int[] use, List<ItemStack> out) {}

    void tick() {
        Plan p = null;
        if (level.hasNeighborSignal(worldPosition)) status = PAUSED;
        else if (kind().template && items.getStackInSlot(TEMPLATE).isEmpty()) status = NO_TEMPLATE;
        else {
            p = plan();
            if (p == null) status = NEED;
            else if (!fits(p.out, false)) {
                status = FULL;
                p = null;
            } else status = WORKING;
        }
        if (p == null) {
            if (progress != 0) setChanged();
            progress = 0;
        } else if (++progress >= kind().time) {
            for (int i = 0; i < N; i++) if (p.use[i] > 0) items.extractItem(IN + i, p.use[i], false);
            fits(p.out, true);
            progress = 0;
            setChanged();
        }
        boolean lit = status == WORKING;
        BlockState s = getBlockState();
        if (s.getValue(MachineBlock.LIT) != lit) level.setBlock(worldPosition, s.setValue(MachineBlock.LIT, lit), 3);
    }

    private Plan plan() {
        if (kind() == NuMachines.Kind.REFINERY) {
            for (int i = 0; i < N; i++) {
                ItemStack st = items.getStackInSlot(IN + i);
                if (st.isEmpty()) continue;
                var r = level.getRecipeManager().getRecipeFor(RecipeType.SMELTING, new SingleRecipeInput(st), level);
                if (r.isEmpty()) continue;
                int[] use = new int[N];
                use[i] = 1;
                return new Plan(use, List.of(r.get().value().getResultItem(level.registryAccess()).copy()));
            }
            return null;
        }
        for (RecipeHolder<CraftingRecipe> r : recipes(items.getStackInSlot(TEMPLATE).getItem())) {
            int[] use = new int[N];
            List<ItemStack> out = new ArrayList<>();
            out.add(r.value().getResultItem(level.registryAccess()).copy());
            boolean ok = true;
            NonNullList<Ingredient> ings = r.value().getIngredients();
            for (Ingredient ing : ings) {
                if (ing.isEmpty()) continue;
                int found = -1;
                for (int i = 0; i < N && found < 0; i++) {
                    ItemStack st = items.getStackInSlot(IN + i);
                    if (!st.isEmpty() && st.getCount() > use[i] && ing.test(st)) found = i;
                }
                if (found < 0) {
                    ok = false;
                    break;
                }
                use[found]++;
                ItemStack rem = items.getStackInSlot(IN + found).getCraftingRemainingItem();      // 물 양동이 -> 빈 양동이 등
                if (!rem.isEmpty()) out.add(rem.copy());
            }
            if (ok) return new Plan(use, out);
        }
        return null;
    }

    /** 결과를 결과 칸에 넣을 수 있는지 (put 이면 실제로 넣는다) */
    private boolean fits(List<ItemStack> out, boolean put) {
        ItemStack[] slots = new ItemStack[N];
        for (int i = 0; i < N; i++) slots[i] = items.getStackInSlot(OUT + i).copy();
        for (ItemStack o : out) {
            ItemStack left = o.copy();
            for (int i = 0; i < N && !left.isEmpty(); i++)
                if (!slots[i].isEmpty() && ItemStack.isSameItemSameComponents(slots[i], left)) {
                    int n = Math.min(left.getCount(), slots[i].getMaxStackSize() - slots[i].getCount());
                    slots[i].grow(n);
                    left.shrink(n);
                }
            for (int i = 0; i < N && !left.isEmpty(); i++)
                if (slots[i].isEmpty()) {
                    slots[i] = left.copy();
                    left.setCount(0);
                }
            if (!left.isEmpty()) return false;
        }
        if (put) for (int i = 0; i < N; i++) items.setStackInSlot(OUT + i, slots[i]);
        return true;
    }

    // ---------- 저장·화면 ----------
    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider reg) {
        super.saveAdditional(tag, reg);
        tag.put("inv", items.serializeNBT(reg));
        tag.putInt("progress", progress);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider reg) {
        super.loadAdditional(tag, reg);
        if (tag.contains("inv")) items.deserializeNBT(reg, tag.getCompound("inv"));
        progress = tag.getInt("progress");
        cache = null;
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("block." + GundamCreate.ID + "." + kind().id);
    }

    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inv, Player player) {
        return new MachineMenu(id, inv, this);
    }

    @Override
    public void setLevel(Level l) {
        super.setLevel(l);
        cache = null;
    }
}
