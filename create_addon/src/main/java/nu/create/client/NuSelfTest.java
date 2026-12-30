package nu.create.client;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;
import nu.create.mixin.CreativeScreenAccess;
import org.slf4j.Logger;

/**
 * 자동 점검 (배포판에서는 꺼져 있음): -Dnu.selftest=&lt;대본 파일&gt; 로 켠다.
 * 제목 화면이 뜨면 평지 창작 월드를 새로 만들고, 들어간 뒤 틱마다 대본 줄 "틱|일" 을 한다.
 * 일: 명령 (/ 없이), shot &lt;이름&gt; (화면 사진), tab &lt;탭 id&gt; (창작 인벤토리 탭 열기), close (화면 닫기), use (든 것 우클릭), third / first (카메라), quit
 * 결과는 로그에 "NUTEST" 로 남는다.
 */
final class NuSelfTest {
    private NuSelfTest() {}

    private static final Logger LOG = LogUtils.getLogger();
    private record Step(int tick, String what) {}
    private static final List<Step> STEPS = new ArrayList<>();
    private static boolean started;
    private static int tick = -1, next;

    static void init() {
        String f = System.getProperty("nu.selftest", "");
        if (f.isEmpty()) return;
        try {
            for (String l : Files.readAllLines(Path.of(f), StandardCharsets.UTF_8)) {
                int k = l.indexOf('|');
                if (k > 0 && !l.startsWith("#")) STEPS.add(new Step(Integer.parseInt(l.substring(0, k).trim()), l.substring(k + 1).trim()));
            }
        } catch (java.io.IOException e) {
            LOG.error("NUTEST 대본을 읽지 못함 {}", f, e);
            return;
        }
        LOG.info("NUTEST 대본 {} 줄", STEPS.size());
        NeoForge.EVENT_BUS.addListener((ClientTickEvent.Post ev) -> tick());
    }

    private static int idle;

    /** 메뉴(제목 화면이나 처음 켤 때의 접근성 안내)가 뜨고 불러오기가 끝나면 월드를 만든다 */
    private static void start(Minecraft mc) {
        started = true;
        mc.options.onboardAccessibility = false;
        GameRules rules = new GameRules();
        rules.getRule(GameRules.RULE_DAYLIGHT).set(false, null);
        rules.getRule(GameRules.RULE_WEATHER_CYCLE).set(false, null);
        rules.getRule(GameRules.RULE_DOMOBSPAWNING).set(false, null);
        LevelSettings s = new LevelSettings("nutest", GameType.CREATIVE, false, Difficulty.PEACEFUL, true, rules, WorldDataConfiguration.DEFAULT);
        mc.createWorldOpenFlows().createFreshLevel("nutest" + System.currentTimeMillis() % 100000, s, new WorldOptions(12345L, false, false),
            ra -> ra.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(), new TitleScreen());
    }

    private static void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (!started && mc.level == null && mc.screen != null && mc.getOverlay() == null && ++idle > 40) start(mc);
        if (mc.player == null || mc.level == null) return;
        tick++;
        while (next < STEPS.size() && STEPS.get(next).tick <= tick) {
            String w = STEPS.get(next++).what;
            try {
                run(mc, w);
            } catch (RuntimeException e) {
                LOG.error("NUTEST FAIL 대본 '{}'", w, e);
            }
        }
    }

    private static void run(Minecraft mc, String w) {
        LOG.info("NUTEST {} {}", tick, w);
        if (w.startsWith("shot ")) {
            String name = w.substring(5) + ".png";
            Screenshot.grab(mc.gameDirectory, name, mc.getMainRenderTarget(), m -> LOG.info("NUTEST shot {}", name));
        } else if (w.startsWith("tab ")) {
            ResourceLocation id = ResourceLocation.parse(w.substring(4));
            var tab = BuiltInRegistries.CREATIVE_MODE_TAB.get(id);
            if (tab == null) {
                LOG.error("NUTEST FAIL 탭 없음 {}", id);
                return;
            }
            CreativeModeInventoryScreen scr = new CreativeModeInventoryScreen(mc.player, mc.player.connection.enabledFeatures(), true);
            mc.setScreen(scr);
            ((CreativeScreenAccess) scr).nu$selectTab(tab);
        } else if (w.equals("close")) mc.setScreen(null);
        else if (w.startsWith("slot ")) mc.player.getInventory().selected = Integer.parseInt(w.substring(5).trim());
        else if (w.equals("use")) mc.gameMode.useItem(mc.player, net.minecraft.world.InteractionHand.MAIN_HAND);
        else if (w.startsWith("useblock ")) {      // 블록 우클릭 (기계 화면 열기 등): useblock x y z
            String[] a = w.substring(9).trim().split("\\s+");
            net.minecraft.core.BlockPos p = new net.minecraft.core.BlockPos(Integer.parseInt(a[0]), Integer.parseInt(a[1]), Integer.parseInt(a[2]));
            mc.gameMode.useItemOn(mc.player, net.minecraft.world.InteractionHand.MAIN_HAND,
                new net.minecraft.world.phys.BlockHitResult(net.minecraft.world.phys.Vec3.atCenterOf(p), net.minecraft.core.Direction.UP, p, false));
        }
        else if (w.equals("third")) mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_BACK);
        else if (w.equals("first")) mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
        else if (w.equals("nochat")) mc.options.chatVisibility().set(net.minecraft.world.entity.player.ChatVisiblity.HIDDEN);
        else if (w.equals("quit")) {
            LOG.info("NUTEST END");
            mc.stop();
        } else mc.player.connection.sendCommand(w);
    }
}
