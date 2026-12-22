package nu.blocks;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.creativetab.v1.FabricCreativeModeTab;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** 건다리움 장갑 블록. 종류와 색은 blocks.json(생성 파일)에서 읽는다. */
public class GundariumBlocks implements ModInitializer {
    public static final String ID = "nu_blocks";
    /** 철 블록은 경도 5, 폭발 저항 6 */
    private static final float HARDNESS = 7.0F, RESISTANCE = 60.0F;

    @Override
    public void onInitialize() {
        List<Item> items = new ArrayList<>();
        JsonObject root;
        try (InputStreamReader in = new InputStreamReader(GundariumBlocks.class.getResourceAsStream("/nu_blocks.blocks.json"), StandardCharsets.UTF_8)) {
            root = JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        for (JsonElement e : root.getAsJsonArray("blocks")) {
            JsonObject o = e.getAsJsonObject();
            Identifier id = Identifier.fromNamespaceAndPath(ID, o.get("id").getAsString());
            int light = o.get("light").getAsInt();
            ResourceKey<Block> blockKey = ResourceKey.create(Registries.BLOCK, id);
            Block block = Registry.register(BuiltInRegistries.BLOCK, blockKey, new Block(BlockBehaviour.Properties.of().setId(blockKey)
                .strength(HARDNESS, RESISTANCE).requiresCorrectToolForDrops().sound(SoundType.NETHERITE_BLOCK).lightLevel(s -> light)));
            ResourceKey<Item> itemKey = ResourceKey.create(Registries.ITEM, id);
            items.add(Registry.register(BuiltInRegistries.ITEM, itemKey, new BlockItem(block, new Item.Properties().setId(itemKey).useBlockDescriptionPrefix())));
        }
        ResourceKey<CreativeModeTab> tab = ResourceKey.create(Registries.CREATIVE_MODE_TAB, Identifier.fromNamespaceAndPath(ID, "armor"));
        Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB, tab,
            FabricCreativeModeTab.builder().title(Component.translatable("itemGroup.nu_blocks.armor")).icon(() -> new ItemStack(items.get(0))).build());
        CreativeModeTabEvents.modifyOutputEvent(tab).register(out -> items.reversed().forEach(item -> out.prepend(item)));
        UnitItem.register();
        UnitKeys.register();
    }
}
