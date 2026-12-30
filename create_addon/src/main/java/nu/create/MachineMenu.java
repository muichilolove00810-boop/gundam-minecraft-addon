package nu.create;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;
import net.neoforged.neoforge.items.SlotItemHandler;

/** 기계 화면: 왼쪽 재료 3x3, 가운데 견본 칸과 진행 화살표, 오른쪽 결과 3x3, 아래 내 가방 */
public class MachineMenu extends AbstractContainerMenu {
    public static final int IN_X = 8, OUT_X = 116, TOP = 18, TEMPLATE_X = 80, TEMPLATE_Y = 18, INV_Y = 84;
    public final NuMachines.Kind kind;
    public final BlockPos pos;
    private final ContainerData data;
    private final int machineSlots;

    /** 서버 */
    MachineMenu(int id, Inventory inv, MachineBlockEntity be) {
        this(id, inv, be.items, be.data, be.getBlockPos(), be.kind());
    }

    /** 클라이언트 (칸 내용은 서버가 보내 준다) */
    MachineMenu(int id, Inventory inv, BlockPos pos, NuMachines.Kind kind) {
        this(id, inv, new ItemStackHandler(MachineBlockEntity.SIZE) {
            @Override
            public boolean isItemValid(int slot, ItemStack st) {
                return slot < MachineBlockEntity.OUT;
            }

            @Override
            public int getSlotLimit(int slot) {
                return slot == MachineBlockEntity.TEMPLATE ? 1 : 64;
            }
        }, new SimpleContainerData(3), pos, kind);
    }

    private MachineMenu(int id, Inventory inv, IItemHandler h, ContainerData data, BlockPos pos, NuMachines.Kind kind) {
        super(NuMachines.MENU.get(), id);
        this.kind = kind;
        this.pos = pos;
        this.data = data;
        int n = 0;
        for (int r = 0; r < 3; r++)
            for (int c = 0; c < 3; c++, n++) addSlot(new SlotItemHandler(h, MachineBlockEntity.IN + r * 3 + c, IN_X + c * 18, TOP + r * 18));
        for (int r = 0; r < 3; r++)
            for (int c = 0; c < 3; c++, n++) addSlot(new SlotItemHandler(h, MachineBlockEntity.OUT + r * 3 + c, OUT_X + c * 18, TOP + r * 18));
        if (kind.template) {
            addSlot(new SlotItemHandler(h, MachineBlockEntity.TEMPLATE, TEMPLATE_X, TEMPLATE_Y) {
                @Override
                public int getMaxStackSize() {
                    return 1;
                }
            });
            n++;
        }
        machineSlots = n;
        for (int r = 0; r < 3; r++)
            for (int c = 0; c < 9; c++) addSlot(new Slot(inv, 9 + r * 9 + c, 8 + c * 18, INV_Y + r * 18));
        for (int c = 0; c < 9; c++) addSlot(new Slot(inv, c, 8 + c * 18, INV_Y + 58));
        addDataSlots(data);
    }

    public int progress() {
        return data.get(0);
    }

    public int time() {
        return Math.max(1, data.get(1));
    }

    public int status() {
        return data.get(2);
    }

    @Override
    public boolean stillValid(Player p) {
        return p.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 64
            && p.level().getBlockState(pos).getBlock() instanceof MachineBlock;
    }

    /** 쉬프트 클릭: 기계 칸 -> 가방, 가방 -> 재료 칸 (안 들어가면 견본 칸) */
    @Override
    public ItemStack quickMoveStack(Player p, int index) {
        Slot s = slots.get(index);
        if (!s.hasItem()) return ItemStack.EMPTY;
        ItemStack st = s.getItem(), copy = st.copy();
        if (index < machineSlots) {
            if (!moveItemStackTo(st, machineSlots, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveItemStackTo(st, 0, 9, false) && !(kind.template && moveItemStackTo(st, 18, 19, false))) return ItemStack.EMPTY;
        if (st.isEmpty()) s.setByPlayer(ItemStack.EMPTY);
        else s.setChanged();
        if (st.getCount() == copy.getCount()) return ItemStack.EMPTY;
        s.onTake(p, st);
        return copy;
    }
}
