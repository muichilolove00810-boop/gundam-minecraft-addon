package nu.create;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/** 처음 들어온 플레이어에게 '건담 제작 안내' 책 (야생에서 기체까지 가는 순서) */
final class NuGuide {
    private NuGuide() {}

    private static final String[] PAGES = {
        "§l건담 제작 안내§r\n\n야생에서 기체까지:\n\n1. 건다리움 광석\n2. 원석 -> 주괴\n3. 건다리움 합금\n4. 장갑판 · 프레임 · 핵융합로\n5. 기체 생성알\n\n자세한 제작법은 아이템 목록(JEI)에서 아이템을 누르면 보입니다.",
        "§l1. 광석§r\n\n건다리움 광석은 철처럼 지하 y -56 ~ 56 에 있습니다. 철 곡괭이 이상으로 캐면 원석이 나옵니다.\n\n한 번에 캐기 모드가 있으면 그 키를 누른 채 캐서 이어진 광석을 한꺼번에 캘 수 있습니다.",
        "§l2. 주괴§r\n\n원석을 화로·용광로에서 구우면 건다리움 주괴.\n\n§l건다리움 정련기§r 를 만들면 깔때기로 원석을 넣어 자동으로 굽습니다.",
        "§l3. 합금§r\n\n작업대: 철 주괴 4 + 건다리움 주괴 4 + 가운데 레드스톤 -> 합금 4개.\n\nCreate 가 있으면 가열한 섞개로도 만듭니다.",
        "§l4. 부품§r\n\n장갑판: 합금 4 -> 3개\n무버블 프레임: 합금 4 + 피스톤\n핵융합로 Mk.I~V: 합금 + 등급 재료(구리·철·금 블록, 다이아몬드, 네더라이트) + 레드스톤 블록\n\n§l재료 가공기§r 에 견본을 넣으면 자동으로 계속 만듭니다.",
        "§l5. 기체§r\n\n기체마다 장갑판·프레임·핵융합로와 무기 재료로 생성알을 만듭니다. 우클릭하면 앞쪽에 기체가 나오고, 타면 조종합니다.\n\n§lMS 조립 공장§r 에 생성알을 견본으로 넣으면 재료가 모일 때마다 조립합니다.",
        "§l무인 MS§r\n\n지상에서 가끔 무인 MS 가 나타나 빔을 쏩니다. 쓰러뜨리면 건다리움 주괴·합금·장갑판, 가끔 프레임과 핵융합로를 떨어뜨립니다.\n\n나오지 않게: /gamerule nuWildMs false",
    };

    static void register() {
        NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedInEvent ev) -> {
            Player p = ev.getEntity();
            CompoundTag keep = p.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
            if (keep.getBoolean("nu_guide")) return;
            keep.putBoolean("nu_guide", true);
            p.getPersistentData().put(Player.PERSISTED_NBT_TAG, keep);
            p.getInventory().add(book());
        });
    }

    static ItemStack book() {
        List<Filterable<Component>> pages = new ArrayList<>();
        for (String s : PAGES) pages.add(Filterable.passThrough(Component.literal(s)));
        ItemStack b = new ItemStack(Items.WRITTEN_BOOK);
        b.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(Filterable.passThrough("건담 제작 안내"), "건담 모드", 0, pages, true));
        return b;
    }
}
