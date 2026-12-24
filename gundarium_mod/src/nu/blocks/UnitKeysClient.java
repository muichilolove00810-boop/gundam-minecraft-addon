package nu.blocks;

import java.util.List;
import java.util.stream.Stream;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.minecraft.client.KeyMapping;
import net.minecraft.resources.Identifier;

/** 방향키, Page Up/Down, 오른쪽 Ctrl 을 분리 유닛 조종 키로 등록한다 (설정 > 조작에서 바꿀 수 있음) */
public class UnitKeysClient implements ClientModInitializer {
    private int sent;

    private record Def(String name, int key) {}

    @Override
    public void onInitializeClient() {
        KeyMapping.Category category = KeyMapping.Category.register(Identifier.fromNamespaceAndPath(GundariumBlocks.ID, "units"));
        List<KeyMapping> keys = Stream.of(new Def("forward", 265), new Def("back", 264), new Def("left", 263), new Def("right", 262), new Def("up", 266), new Def("down", 267), new Def("fire", 345))
            .map(d -> KeyMappingHelper.registerKeyMapping(new KeyMapping("key." + GundariumBlocks.ID + "." + d.name(), d.key(), category))).toList();
        ClientTickEvents.START_CLIENT_TICK.register(GearClient::tick);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (client.player == null || !ClientPlayNetworking.canSend(UnitKeys.Keys.TYPE)) {
                sent = 0;
                return;
            }
            int bits = 0;
            for (int i = 0; i < keys.size(); i++) if (keys.get(i).isDown()) bits |= 1 << i;
            if (bits != sent) ClientPlayNetworking.send(new UnitKeys.Keys(sent = bits));
        });
    }
}
