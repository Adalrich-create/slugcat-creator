using System;
using System.Reflection;
using BepInEx.Logging;
using HarmonyLib;

namespace SlugcatCreator
{
    internal static class DressMySlugcatCompatibility
    {
        private static MethodInfo lookup;

        internal static void Register(Harmony harmony, ManualLogSource log)
        {
            Type customization = AccessTools.TypeByName("DressMySlugcat.Customization");
            if (customization == null)
                return;

            Type hooks = AccessTools.TypeByName("DressMySlugcat.Hooks.PlayerGraphicsHooks");
            if (hooks == null)
                return;

            lookup = AccessTools.Method(customization, "For",
                new[] { typeof(string), typeof(int), typeof(bool) });
            MethodInfo initiate = AccessTools.Method(hooks, "InitiateCustomGraphics",
                new[] { typeof(PlayerGraphics), typeof(RoomCamera.SpriteLeaser), typeof(RoomCamera) });
            if (lookup == null || initiate == null)
                return;

            try
            {
                harmony.Patch(initiate, prefix: new HarmonyMethod(
                    typeof(DressMySlugcatCompatibility), "HasCustomization"));
            }
            catch (Exception error)
            {
                log.LogWarning(error);
            }
        }

        private static bool HasCustomization(PlayerGraphics __0)
        {
            Player player = __0 == null ? null : __0.owner as Player;
            var game = player == null || player.abstractCreature == null
                || player.abstractCreature.world == null ? null : player.abstractCreature.world.game;
            if (game == null || !game.IsStorySession || game.StoryCharacter == null
                || !game.StoryCharacter.value.StartsWith("sccreator_", StringComparison.Ordinal))
                return true;

            if (player.slugcatStats == null || player.slugcatStats.name == null || player.playerState == null)
                return false;

            // The unmerged lookup returns null when DMS has no preset. Keep the sprites
            // the game already created instead of entering DMS's merge path in that case.
            return lookup.Invoke(null, new object[] {
                player.slugcatStats.name.value, player.playerState.playerNumber, false
            }) != null;
        }
    }
}
