package nutest;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.world.scores.Objective;
import net.minecraft.world.scores.ScoreHolder;
import net.minecraft.world.scores.Scoreboard;

/** 자동 점검 전용 (배포하지 않음): 점수 zk 에 적힌 대로 진짜 키 입력을 흉내 낸다. #slot 핫바, #use 우클릭 1번, #atk 왼쪽 클릭 1번, #keys 누르고 있을 키 */
public class TestKeys implements ClientModInitializer {
    private static final String[] HOLD = {"key.nu_blocks.forward", "key.nu_blocks.back", "key.nu_blocks.left", "key.nu_blocks.right", "key.nu_blocks.up", "key.nu_blocks.down", "key.nu_blocks.fire",
        "key.forward", "key.back", "key.left", "key.right", "key.jump", "key.sprint", "key.sneak"};
    private static final java.util.Set<String> SKIP = java.util.Set.of("selectWorld.backupJoinSkipButton", "gui.proceed", "gui.yes", "selectWorld.warning.proceed");
    private int last, wait, view, after;
    private Object pressed;

    @Override
    public void onInitializeClient() {
        ClientTickEvents.START_CLIENT_TICK.register(mc -> {
            // 월드를 열 때 뜨는 확인 화면: '그냥 시작' 단추를 직접 누른다 (창이 가려져 있거나 최소화돼도 된다)
            var screen = mc.gui.screen();
            if (screen != null && screen != pressed && mc.level == null && ++wait > 10) for (var w : screen.children())
                if (w instanceof Button b && b.active && b.getMessage().getContents() instanceof TranslatableContents c && SKIP.contains(c.getKey())) { wait = 0; pressed = screen; System.out.println("ZT press " + c.getKey()); b.onPress(new KeyEvent(257, 0, 0)); return; }
            var server = mc.getSingleplayerServer();
            if (server == null || mc.player == null) return;
            Scoreboard board = server.getScoreboard();
            Objective o = board.getObjective("zk");
            if (o == null) return;
            var rate = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#rate"), o);
            if (rate.get() > 0) {
                float r = rate.get();
                rate.set(0);
                server.execute(() -> server.tickRateManager().setTickRate(r));
            }
            var slot = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#slot"), o);
            if (slot.get() > 0) mc.player.getInventory().setSelectedSlot(slot.get() - 1);
            var use = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#use"), o);
            if (use.get() > 0) {
                KeyMapping.click(InputConstants.getKey(KeyMapping.get("key.use").saveString()));
                use.set(0);
                after = 4;
                System.out.println("ZT click screen=" + (screen == null ? "-" : screen.getClass().getSimpleName()) + " overlay=" + (mc.gui.overlay() != null) + " using=" + mc.player.isUsingItem() + " hit=" + (mc.hitResult == null ? "null" : mc.hitResult.getType()) + " destroy=" + mc.gameMode.isDestroying() + " focus=" + mc.isWindowActive() + " item=" + mc.player.getMainHandItem().getHoverName().getString() + " mode=" + mc.gameMode.getPlayerMode() + " paused=" + mc.isPaused());
            }
            if (after > 0) {      // 누른 뒤 서버가 받았는지
                after--;
                var sp = server.getPlayerList().getPlayers().get(0);
                System.out.println("ZT after loaded=" + sp.connection.hasClientLoaded() + " busy=" + mc.player.isHandsBusy() + " server item=" + sp.getMainHandItem().getHoverName().getString() + " used=" + sp.getStats().getValue(net.minecraft.stats.Stats.ITEM_USED.get(sp.getMainHandItem().getItem())) + " mode=" + sp.gameMode() + " vehicle=" + sp.getVehicle() + " cooldown=" + sp.getCooldowns().isOnCooldown(sp.getMainHandItem()));
            }
            var atk = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#atk"), o);      // 왼쪽 클릭 1번 (근접 공격)
            if (atk.get() > 0) {
                KeyMapping.click(InputConstants.getKey(KeyMapping.get("key.attack").saveString()));
                atk.set(0);
                System.out.println("ZT attack hit=" + (mc.hitResult == null ? "null" : mc.hitResult.getType()));
            }
            int cam = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#cam"), o).get();      // 0 1인칭, 1 뒤, 2 앞
            if (cam != view) System.out.println("ZT cam " + cam + " was " + mc.options.getCameraType() + " entity " + mc.getCameraEntity());
            if (cam != view) mc.options.setCameraType(net.minecraft.client.CameraType.values()[view = cam]);
            int keys = board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#keys"), o).get();
            if (keys != last) for (int i = 0; i < HOLD.length; i++) KeyMapping.get(HOLD[i]).setDown((keys >> i & 1) == 1);
            last = keys;
        });
    }
}
