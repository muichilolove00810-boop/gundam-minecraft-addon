package nu.create.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import nu.create.GundamCreate;
import nu.create.MachineMenu;

/** 기계 화면 (그림 파일 없이 사각형으로 그린다): 칸 테두리, 진행 화살표, 상태 글 */
public class MachineScreen extends AbstractContainerScreen<MachineMenu> {
    private static final int BG = 0xFF2B3036, PANEL = 0xFF3A414A, EDGE = 0xFF5E6B78, SLOT = 0xFF1C2024, ARROW = 0xFF555E68;
    private static final String[] STATUS = {"idle", "working", "need", "full", "paused", "no_template"};
    private final int accent;

    public MachineScreen(MachineMenu m, Inventory inv, Component title) {
        super(m, inv, title);
        imageWidth = 176;
        imageHeight = 166;
        inventoryLabelY = MachineMenu.INV_Y - 11;
        accent = switch (m.kind) {
            case REFINERY -> 0xFFE8743B;
            case FABRICATOR -> 0xFF3B8CE8;
            case ASSEMBLER -> 0xFFE8C43B;
        };
    }

    @Override
    protected void renderBg(GuiGraphics g, float dt, int mx, int my) {
        int x = leftPos, y = topPos;
        g.fill(x, y, x + imageWidth, y + imageHeight, EDGE);
        g.fill(x + 1, y + 1, x + imageWidth - 1, y + imageHeight - 1, BG);
        g.fill(x + 4, y + 13, x + imageWidth - 4, y + 76, PANEL);
        g.fill(x + 1, y + 1, x + imageWidth - 1, y + 3, accent);
        for (Slot s : menu.slots) {
            g.fill(x + s.x - 1, y + s.y - 1, x + s.x + 17, y + s.y + 17, EDGE);
            g.fill(x + s.x, y + s.y, x + s.x + 16, y + s.y + 16, SLOT);
        }
        int ax = x + 78, ay = y + 52, w = 22;      // 화살표: 몸통 + 머리, 진행만큼 색이 찬다
        int done = menu.progress() * w / menu.time();
        for (int i = 0; i < w; i++) {
            int c = i < done ? accent : ARROW, h = i < w - 7 ? 2 : (w - i);
            g.fill(ax + i, ay - h, ax + i + 1, ay + h + 1, c);
        }
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mx, int my) {
        g.drawString(font, title, 8, 4, 0xFFFFFFFF, false);
        g.drawString(font, playerInventoryTitle, 8, inventoryLabelY, 0xFFBFC8D0, false);
        if (menu.kind.template) g.drawString(font, Component.translatable("gui." + GundamCreate.ID + ".machine.template"), MachineMenu.TEMPLATE_X - 2, MachineMenu.TEMPLATE_Y + 18, 0xFFBFC8D0, false);
        int st = Math.min(Math.max(menu.status(), 0), STATUS.length - 1);
        Component s = Component.translatable("gui." + GundamCreate.ID + ".machine." + STATUS[st]);
        g.drawString(font, s, (imageWidth - font.width(s)) / 2, 63, st == 1 ? 0xFF8CF08C : 0xFFF0C080, false);
    }

    @Override
    public void render(GuiGraphics g, int mx, int my, float dt) {
        super.render(g, mx, my, dt);
        renderTooltip(g, mx, my);
    }
}
