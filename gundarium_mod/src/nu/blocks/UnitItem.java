package nu.blocks;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.creativetab.v1.FabricCreativeModeTab;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.ServerFunctionManager;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.Level;

/** 기체 소환 아이템. 우클릭하면 데이터팩의 ms:summon/&lt;id&gt; 를 실행한다 (치트 허용 여부와 무관). 목록은 units.json(생성 파일) */
public class UnitItem extends Item {
    private final Identifier function;

    private UnitItem(String id, Properties p) {
        super(p);
        function = Identifier.fromNamespaceAndPath("ms", "summon/" + id);
    }

    @Override
    public InteractionResult use(Level level, Player player, InteractionHand hand) {
        if (!(level instanceof ServerLevel world)) return InteractionResult.SUCCESS;
        ItemStack stack = player.getItemInHand(hand);
        ServerFunctionManager functions = world.getServer().getFunctions();
        var summon = functions.get(function);
        if (summon.isEmpty()) {
            player.sendOverlayMessage(Component.translatable("message." + GundariumBlocks.ID + ".no_datapack").withStyle(ChatFormatting.RED));
            return InteractionResult.FAIL;
        }
        player.getCooldowns().addCooldown(stack, 20);
        functions.execute(summon.get(), functions.getGameLoopSender().withEntity(player).withLevel(world).withPosition(player.position()).withRotation(player.getRotationVector()));
        stack.consume(1, player);
        return InteractionResult.SUCCESS_SERVER;
    }

    static void register() {
        List<Item> items = new ArrayList<>();
        JsonObject root;
        try (InputStreamReader in = new InputStreamReader(UnitItem.class.getResourceAsStream("/nu_blocks.units.json"), StandardCharsets.UTF_8)) {
            root = JsonParser.parseReader(in).getAsJsonObject();
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        for (JsonElement e : root.getAsJsonArray("units")) {
            JsonObject o = e.getAsJsonObject();
            String id = o.get("id").getAsString();
            List<Component> lore = new ArrayList<>();
            for (JsonElement l : o.getAsJsonArray("lore")) lore.add(Component.literal(l.getAsString()).withStyle(s -> s.withItalic(false).withColor(ChatFormatting.GRAY)));
            ResourceKey<Item> key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "unit_" + id));
            items.add(Registry.register(BuiltInRegistries.ITEM, key, new UnitItem(id, new Item.Properties().setId(key).stacksTo(16).component(DataComponents.LORE, new ItemLore(lore)))));
        }
        ResourceKey<CreativeModeTab> tab = ResourceKey.create(Registries.CREATIVE_MODE_TAB, Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "units"));
        Registry.register(BuiltInRegistries.CREATIVE_MODE_TAB, tab,
            FabricCreativeModeTab.builder().title(Component.translatable("itemGroup." + GundariumBlocks.ID + ".units")).icon(() -> new ItemStack(items.get(0))).build());
        CreativeModeTabEvents.modifyOutputEvent(tab).register(out -> items.reversed().forEach(item -> out.prepend(item)));
    }
}
