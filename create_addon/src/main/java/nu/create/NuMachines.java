package nu.create;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * 자동 공정 기계 3종: 건다리움 정련기 (굽기), 재료 가공기 (견본 재료를 계속 만듦), MS 조립 공장 (견본 기체를 계속 조립).
 * 깔때기·호퍼·Create 벨트로 위·옆에서 재료를 넣고 아래(또는 어느 쪽이든)에서 결과를 뺀다. 레드스톤 신호를 받으면 멈춘다.
 */
public final class NuMachines {
    private NuMachines() {}

    /** id, 한 번 만드는 데 걸리는 틱, 견본 칸이 있는지 */
    public enum Kind {
        REFINERY("gundarium_refinery", 40, false),
        FABRICATOR("material_fabricator", 60, true),
        ASSEMBLER("ms_assembly_factory", 200, true);

        public final String id;
        public final int time;
        public final boolean template;

        Kind(String id, int time, boolean template) {
            this.id = id;
            this.time = time;
            this.template = template;
        }
    }

    private static final DeferredRegister<BlockEntityType<?>> BE_TYPES = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, GundamCreate.ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, GundamCreate.ID);
    public static final List<DeferredBlock<MachineBlock>> BLOCKS = new ArrayList<>();
    public static final List<DeferredItem<? extends Item>> ITEMS = new ArrayList<>();
    public static DeferredHolder<BlockEntityType<?>, BlockEntityType<MachineBlockEntity>> BE;
    public static final DeferredHolder<MenuType<?>, MenuType<MachineMenu>> MENU =
        MENUS.register("machine", () -> IMenuTypeExtension.create((id, inv, buf) -> new MachineMenu(id, inv, buf.readBlockPos(), Kind.values()[buf.readVarInt()])));

    static void register(DeferredRegister.Blocks blocks, DeferredRegister.Items items, IEventBus bus) {
        com.google.gson.JsonObject LORE = new com.google.gson.JsonObject();      // 아이템 설명 (source/create_addon.py 가 만든다)
        for (var e : GundamCreate.read("/nu_blocks.machines.json").getAsJsonArray("machines"))
            LORE.add(e.getAsJsonObject().get("id").getAsString(), e.getAsJsonObject().getAsJsonArray("lore"));
        for (Kind k : Kind.values()) {
            DeferredBlock<MachineBlock> b = blocks.register(k.id, () -> new MachineBlock(k, BlockBehaviour.Properties.of()
                .strength(5.0F, 12.0F).requiresCorrectToolForDrops().sound(SoundType.NETHERITE_BLOCK)
                .lightLevel(s -> s.getValue(BlockStateProperties.LIT) ? 10 : 0)));
            BLOCKS.add(b);
            java.util.List<net.minecraft.network.chat.Component> lore = new ArrayList<>();
            if (LORE.has(k.id)) for (var l : LORE.getAsJsonArray(k.id))
                lore.add(net.minecraft.network.chat.Component.literal(l.getAsString()).withStyle(st -> st.withItalic(false).withColor(net.minecraft.ChatFormatting.GRAY)));
            ITEMS.add(items.registerSimpleBlockItem(b, new Item.Properties().component(net.minecraft.core.component.DataComponents.LORE, new net.minecraft.world.item.component.ItemLore(lore))));
        }
        BE = BE_TYPES.register("machine", () -> BlockEntityType.Builder.of(MachineBlockEntity::new,
            BLOCKS.stream().map(DeferredBlock::get).toArray(MachineBlock[]::new)).build(null));
        BE_TYPES.register(bus);
        MENUS.register(bus);
        bus.addListener((RegisterCapabilitiesEvent ev) -> ev.registerBlockEntity(Capabilities.ItemHandler.BLOCK, BE.get(), (be, side) -> be.automation()));
    }
}
