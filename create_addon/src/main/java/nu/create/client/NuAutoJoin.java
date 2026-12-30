package nu.create.client;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.resolver.ServerAddress;

/**
 * 한 번만 서버에 바로 접속: 게임 폴더의 config/nu_autojoin.txt 에 서버 주소가 있으면 타이틀 화면이 처음 나올 때 그 파일을 지우고 접속한다.
 * (바탕화면 "건담 서버 접속" 바로가기가 이 파일을 만든다. 파일이 없으면 아무것도 하지 않는다)
 */
final class NuAutoJoin {
    private static boolean done;

    private NuAutoJoin() {}

    static void tick(Minecraft mc) {
        if (done || !(mc.screen instanceof TitleScreen title)) return;
        done = true;
        Path f = mc.gameDirectory.toPath().resolve("config").resolve("nu_autojoin.txt");
        String addr;
        try {
            if (!Files.isRegularFile(f)) return;
            addr = Files.readString(f, StandardCharsets.UTF_8).trim();
            Files.deleteIfExists(f);
        } catch (java.io.IOException e) {
            return;
        }
        if (addr.isEmpty() || !ServerAddress.isValidAddress(addr)) return;
        ServerData data = new ServerData("건담 서버", addr, ServerData.Type.OTHER);
        ConnectScreen.startConnecting(title, mc, ServerAddress.parseString(addr), data, false, null);
    }
}
