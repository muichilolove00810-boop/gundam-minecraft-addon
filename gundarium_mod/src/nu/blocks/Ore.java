package nu.blocks;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;

/** 건다리움 광물: 광석(돌·심층암), 원석, 주괴, 원석 블록, 주괴 블록. 목록은 ores.json(생성 파일), 생성 규칙은 data/nu_blocks/worldgen */
public final class Ore {
    private Ore() {}

    public static void register() {
        JsonObject root;
        try (InputStreamReader in = new InputStreamReader(Ore.class.getResourceAsStream("/nu_blocks.ores.json"), StandardCharsets.UTF_8)) {
            root = JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        List<Item> items = new ArrayList<>();
        for (JsonElement e : root.getAsJsonArray("blocks")) {
            JsonObject o = e.getAsJsonObject();
            Identifier id = Identifier.fromNamespaceAndPath(GundariumBlocks.ID, o.get("id").getAsString());
            SoundType sound = switch (o.get("sound").getAsString()) {
                case "deepslate" -> SoundType.DEEPSLATE;
                case "metal" -> SoundType.METAL;
                default -> SoundType.STONE;
            };
            ResourceKey<Block> bk = ResourceKey.create(Registries.BLOCK, id);
            Block block = Registry.register(BuiltInRegistries.BLOCK, bk, new Block(BlockBehaviour.Properties.of().setId(bk)
                .strength(o.get("hard").getAsFloat(), o.get("res").getAsFloat()).requiresCorrectToolForDrops().sound(sound)));
            ResourceKey<Item> ik = ResourceKey.create(Registries.ITEM, id);
            items.add(Registry.register(BuiltInRegistries.ITEM, ik, new BlockItem(block, new Item.Properties().setId(ik).useBlockDescriptionPrefix())));
        }
        for (JsonElement e : root.getAsJsonArray("items")) {
            ResourceKey<Item> ik = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(GundariumBlocks.ID, e.getAsJsonObject().get("id").getAsString()));
            items.add(Registry.register(BuiltInRegistries.ITEM, ik, new Item(new Item.Properties().setId(ik))));
        }
        // "건담 재료" 탭 맨 앞에: 광석 -> 원석 -> 주괴 순
        ResourceKey<CreativeModeTab> tab = ResourceKey.create(Registries.CREATIVE_MODE_TAB, Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "materials"));
        CreativeModeTabEvents.modifyOutputEvent(tab).register(out -> items.reversed().forEach(out::prepend));
        // 오버월드 생물 군계 전부의 지하 광석 단계에 건다리움 광맥
        BiomeModifications.addFeature(BiomeSelectors.foundInOverworld(), GenerationStep.Decoration.UNDERGROUND_ORES,
            ResourceKey.create(Registries.PLACED_FEATURE, Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "gundarium_ore")));
    }
}
