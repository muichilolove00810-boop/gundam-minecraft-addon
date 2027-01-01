package nu.create;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.ChatFormatting;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.RangedAttribute;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.DyedItemColor;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.storage.loot.predicates.LootItemConditionType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeModificationEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * 건담 통합 모드 (NeoForge 1.21.1): 건다리움 장갑 블록, 광물, 기체 제작 재료, 기체 335종 (생성알, 세기·진영별 탭).
 * 기체 데이터(함수·구조물·우주 차원)와 모델은 26.3 판에서 source/neo_port.py 가 바꿔 넣는다.
 * 종류 목록은 blocks.json / ores.json / materials.json / units.json / tabs.json (source/create_addon.py 가 만든다).
 * Create 기계 제작법은 data/nu_blocks/recipe/create/ 의 JSON 이며 Create 가 있을 때만 켜진다.
 */
@Mod(GundamCreate.ID)
public class GundamCreate {
    public static final String ID = "nu_blocks";
    /** 철 블록은 경도 5, 폭발 저항 6 (26.3 판과 같은 값) */
    private static final float HARDNESS = 7.0F, RESISTANCE = 60.0F;
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(ID);
    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ID);
    private static final DeferredRegister.DataComponents COMPONENTS = DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, ID);
    private static final DeferredRegister<Attribute> ATTRIBUTES = DeferredRegister.create(Registries.ATTRIBUTE, ID);
    private static final DeferredRegister<LootItemConditionType> CONDITIONS = DeferredRegister.create(Registries.LOOT_CONDITION_TYPE, ID);
    private static final DeferredRegister<com.mojang.serialization.MapCodec<? extends net.minecraft.world.level.levelgen.DensityFunction>> DENSITY =
        DeferredRegister.create(Registries.DENSITY_FUNCTION_TYPE, ID);

    public static final DeferredHolder<DataComponentType<?>, DataComponentType<ResourceLocation>> MODEL =
        COMPONENTS.registerComponentType("model", b -> b.persistent(ResourceLocation.CODEC).networkSynchronized(NuData.ID));
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<NuData.Cmd>> CMD =
        COMPONENTS.registerComponentType("cmd", b -> b.persistent(NuData.Cmd.CODEC).networkSynchronized(NuData.Cmd.STREAM));
    public static final DeferredHolder<DataComponentType<?>, DataComponentType<ResourceLocation>> OVERLAY =
        COMPONENTS.registerComponentType("overlay", b -> b.persistent(ResourceLocation.CODEC).networkSynchronized(NuData.ID));
    /** 26.3 의 camera_distance 속성 (3인칭 카메라 거리, 기본 4) */
    public static final DeferredHolder<Attribute, Attribute> CAMERA_DISTANCE = ATTRIBUTES.register("camera_distance",
        () -> new RangedAttribute("attribute.name." + ID + ".camera_distance", 4.0, 0.0, 128.0).setSyncable(true));
    public static final DeferredHolder<LootItemConditionType, LootItemConditionType> INPUT = CONDITIONS.register("input", () -> new LootItemConditionType(NuKeys.Input.CODEC));
    /** 탭의 진영 이름표 (이름과 색은 아이템마다 컴포넌트로) */
    public static final DeferredItem<Item> FACTION = ITEMS.registerSimpleItem("faction_flag");

    public GundamCreate(IEventBus bus) {
        List<DeferredItem<? extends Item>> blocks = new ArrayList<>(), materials = new ArrayList<>();
        for (JsonElement e : read("/nu_blocks.blocks.json").getAsJsonArray("blocks")) {
            JsonObject o = e.getAsJsonObject();
            int light = o.get("light").getAsInt();
            DeferredBlock<Block> block = BLOCKS.register(o.get("id").getAsString(), () -> new Block(BlockBehaviour.Properties.of()
                .strength(HARDNESS, RESISTANCE).requiresCorrectToolForDrops().sound(SoundType.NETHERITE_BLOCK).lightLevel(s -> light)));
            blocks.add(ITEMS.registerSimpleBlockItem(block));
        }
        JsonObject ores = read("/nu_blocks.ores.json");
        for (JsonElement e : ores.getAsJsonArray("blocks")) {      // 광석 -> 원석 -> 주괴 순으로 재료 탭 맨 앞에
            JsonObject o = e.getAsJsonObject();
            SoundType sound = switch (o.get("sound").getAsString()) {
                case "deepslate" -> SoundType.DEEPSLATE;
                case "metal" -> SoundType.METAL;
                default -> SoundType.STONE;
            };
            float hard = o.get("hard").getAsFloat(), res = o.get("res").getAsFloat();
            materials.add(ITEMS.registerSimpleBlockItem(BLOCKS.register(o.get("id").getAsString(),
                () -> new Block(BlockBehaviour.Properties.of().strength(hard, res).requiresCorrectToolForDrops().sound(sound)))));
        }
        for (JsonElement e : ores.getAsJsonArray("items")) materials.add(ITEMS.registerSimpleItem(e.getAsJsonObject().get("id").getAsString()));
        for (JsonElement e : read("/nu_blocks.materials.json").getAsJsonArray("materials"))
            materials.add(ITEMS.registerSimpleItem(e.getAsJsonObject().get("id").getAsString()));
        tab("armor", () -> blocks.get(0), out -> blocks.forEach(i -> out.accept(i.get())));
        NuMachines.register(BLOCKS, ITEMS, bus);      // 자동 공정 기계 (재료 탭 맨 뒤)
        materials.addAll(NuMachines.ITEMS);
        NuWild.register(ITEMS, bus);      // 야생 무인 MS (생성알은 재료 탭 맨 뒤)
        materials.add(NuWild.EGG);
        NuGuide.register();      // 처음 들어오면 제작 안내 책
        int icon = materials.size() - 2 - NuMachines.ITEMS.size();
        tab("materials", () -> materials.get(icon), out -> materials.forEach(i -> out.accept(i.get())));
        NuGear.register(ITEMS, bus);
        tab("gear", () -> NuGear.ITEMS.get(0), out -> NuGear.ITEMS.forEach(i -> out.accept(i.get())));
        units();
        BLOCKS.register(bus);
        ITEMS.register(bus);
        TABS.register(bus);
        COMPONENTS.register(bus);
        ATTRIBUTES.register(bus);
        CONDITIONS.register(bus);
        DENSITY.register("gradient", () -> NuDensity.Gradient.CODEC);
        DENSITY.register("sqrt", () -> NuDensity.Sqrt.CODEC);
        DENSITY.register(bus);
        bus.addListener((EntityAttributeModificationEvent ev) -> ev.add(EntityType.PLAYER, CAMERA_DISTANCE));
        bus.addListener((RegisterPayloadHandlersEvent ev) -> ev.registrar("1").optional().playToServer(NuKeys.Keys.TYPE, NuKeys.Keys.CODEC, NuKeys::receive));
        NeoForge.EVENT_BUS.addListener((RegisterCommandsEvent ev) -> RotateCommand.register(ev.getDispatcher()));
        NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent ev) -> NuKeys.forget(ev.getEntity().getUUID()));
    }

    /** 기체 생성알: 세기마다 탭 하나, 탭 안은 진영별 (진영 이름표 다음에 그 진영 기체) */
    private void units() {
        Map<String, DeferredItem<Item>> items = new HashMap<>();
        for (JsonElement e : read("/nu_blocks.units.json").getAsJsonArray("units")) {
            JsonObject o = e.getAsJsonObject();
            String id = o.get("id").getAsString();
            List<Component> lore = new ArrayList<>();
            for (JsonElement l : o.getAsJsonArray("lore")) lore.add(Component.literal(l.getAsString()).withStyle(s -> s.withItalic(false).withColor(ChatFormatting.GRAY)));
            ItemLore il = new ItemLore(lore);
            items.put(id, ITEMS.registerItem("unit_" + id, p -> new UnitItem(id, p.stacksTo(16).component(DataComponents.LORE, il))));
        }
        for (JsonElement e : read("/nu_blocks.tabs.json").getAsJsonArray("eras")) {
            JsonObject era = e.getAsJsonObject();
            DeferredItem<Item> icon = items.get(era.get("icon").getAsString());
            List<JsonObject> factions = new ArrayList<>();
            for (JsonElement f : era.getAsJsonArray("factions")) factions.add(f.getAsJsonObject());
            tab("era_" + era.get("key").getAsString(), () -> icon, out -> {
                for (JsonObject f : factions) {
                    ItemStack flag = new ItemStack(FACTION.get());
                    flag.set(DataComponents.ITEM_NAME, Component.literal(f.get("name").getAsString()).withStyle(ChatFormatting.BOLD));
                    flag.set(DataComponents.DYED_COLOR, new DyedItemColor(f.get("color").getAsInt(), false));
                    out.accept(flag);
                    for (JsonElement u : f.getAsJsonArray("units")) out.accept(items.get(u.getAsString()).get());
                }
            });
        }
    }

    private interface Fill {
        void fill(CreativeModeTab.Output out);
    }

    private static void tab(String name, Supplier<DeferredItem<? extends Item>> icon, Fill fill) {
        TABS.register(name, () -> CreativeModeTab.builder().title(Component.translatable("itemGroup." + ID + "." + name))
            .icon(() -> new ItemStack(icon.get().get())).displayItems((params, out) -> fill.fill(out)).build());
    }

    static JsonObject read(String path) {
        try (InputStreamReader in = new InputStreamReader(GundamCreate.class.getResourceAsStream(path), StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }
}
