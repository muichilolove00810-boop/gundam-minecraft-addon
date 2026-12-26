package nu.create;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.ServerFunctionManager;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** 기체 소환 아이템 (생성알). 우클릭하면 모드에 든 데이터의 ms:summon/&lt;id&gt; 를 실행한다 (치트 허용 여부와 무관) */
public class UnitItem extends Item {
    private final ResourceLocation function;

    UnitItem(String id, Properties p) {
        super(p);
        function = ResourceLocation.fromNamespaceAndPath("ms", "summon/" + id);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!(level instanceof ServerLevel world)) return InteractionResultHolder.success(stack);
        ServerFunctionManager functions = world.getServer().getFunctions();
        var summon = functions.get(function);
        if (summon.isEmpty()) {
            player.displayClientMessage(Component.translatable("message." + GundamCreate.ID + ".no_datapack").withStyle(ChatFormatting.RED), true);
            return InteractionResultHolder.fail(stack);
        }
        player.getCooldowns().addCooldown(this, 20);
        functions.execute(summon.get(), functions.getGameLoopSender().withEntity(player).withLevel(world).withPosition(player.position()).withRotation(player.getRotationVector()));
        stack.consume(1, player);
        return InteractionResultHolder.consume(stack);
    }
}
