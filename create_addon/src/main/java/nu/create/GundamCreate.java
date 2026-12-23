package nu.create;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * 건다리움 블록과 기체 제작 재료 (NeoForge 1.21.1, Create 애드온).
 * 종류는 26.3 판 모드와 같은 blocks.json / materials.json (source/create_addon.py 가 만든다)에서 읽는다.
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

    public GundamCreate(IEventBus bus) {
        List<DeferredItem<? extends Item>> blocks = new ArrayList<>(), materials = new ArrayList<>();
        for (JsonElement e : read("/nu_blocks.blocks.json").getAsJsonArray("blocks")) {
            JsonObject o = e.getAsJsonObject();
            int light = o.get("light").getAsInt();
            DeferredBlock<Block> block = BLOCKS.register(o.get("id").getAsString(), () -> new Block(BlockBehaviour.Properties.of()
                .strength(HARDNESS, RESISTANCE).requiresCorrectToolForDrops().sound(SoundType.NETHERITE_BLOCK).lightLevel(s -> light)));
            blocks.add(ITEMS.registerSimpleBlockItem(block));
        }
        for (JsonElement e : read("/nu_blocks.materials.json").getAsJsonArray("materials"))
            materials.add(ITEMS.registerSimpleItem(e.getAsJsonObject().get("id").getAsString()));
        tab("armor", () -> blocks.get(0), blocks);
        tab("materials", () -> materials.get(materials.size() - 1), materials);
        BLOCKS.register(bus);
        ITEMS.register(bus);
        TABS.register(bus);
    }

    private static void tab(String name, Supplier<DeferredItem<? extends Item>> icon, List<DeferredItem<? extends Item>> items) {
        TABS.register(name, () -> CreativeModeTab.builder().title(Component.translatable("itemGroup." + ID + "." + name))
            .icon(() -> new ItemStack(icon.get().get())).displayItems((params, out) -> items.forEach(i -> out.accept(i.get()))).build());
    }

    private static JsonObject read(String path) {
        try (InputStreamReader in = new InputStreamReader(GundamCreate.class.getResourceAsStream(path), StandardCharsets.UTF_8)) {
            return JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }
}
