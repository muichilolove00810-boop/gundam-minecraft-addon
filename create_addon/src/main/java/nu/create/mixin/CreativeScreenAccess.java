package nu.create.mixin;

import net.minecraft.client.gui.screens.inventory.CreativeModeInventoryScreen;
import net.minecraft.world.item.CreativeModeTab;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

/** 자동 점검이 창작 인벤토리의 탭을 고를 때 */
@Mixin(CreativeModeInventoryScreen.class)
public interface CreativeScreenAccess {
    @Invoker("selectTab")
    void nu$selectTab(CreativeModeTab tab);
}
