using System;
using System.Runtime.CompilerServices;
using HarmonyLib;
using SlugBase.Features;
using UnityEngine;

namespace SlugcatCreator
{
    internal static class WingFlight
    {
        internal static readonly GameFeature<bool> Wings = FeatureTypes.GameBool("sccreator/leaf_wings");
        internal static readonly GameFeature<bool> Fur = FeatureTypes.GameBool("sccreator/fluffy");
        internal static readonly GameFeature<string> Variant =
            FeatureTypes.GameString("sccreator/slugcat_variant");

        private const int MaxStamina = 240;
        private sealed class FlightState
        {
            public bool Active;
            public bool JumpHeld;
            public int Stamina = MaxStamina;
        }

        private static readonly ConditionalWeakTable<Player, FlightState> States =
            new ConditionalWeakTable<Player, FlightState>();

        internal static void Register(Harmony harmony)
        {
            harmony.Patch(AccessTools.Method(typeof(Player), "GetInitialSlugcatClass"),
                postfix: new HarmonyMethod(typeof(WingFlight), "SelectVariant"));
            harmony.Patch(AccessTools.Method(typeof(Player), "Update"),
                postfix: new HarmonyMethod(typeof(WingFlight), "UpdateFlight"));
        }

        internal static bool HasWings(Player player)
        {
            bool enabled;
            return player.room != null && Wings.TryGet(player.room.game, out enabled) && enabled;
        }

        internal static bool IsFlying(Player player)
        {
            FlightState state;
            return States.TryGetValue(player, out state) && state.Active;
        }

        private static void SelectVariant(Player __instance)
        {
            var game = __instance.abstractCreature.world.game;
            string variant;
            if (game == null || !game.IsStorySession || __instance.playerState == null
                || __instance.playerState.playerNumber != 0 || !Variant.TryGet(game, out variant)
                || string.IsNullOrEmpty(variant))
                return;
            var native = new SlugcatStats.Name(variant, false);
            if (native.Index >= 0)
                __instance.SlugCatClass = native;
        }

        private static void UpdateFlight(Player __instance)
        {
            if (!HasWings(__instance) || __instance.playerState == null
                || __instance.playerState.playerNumber != 0)
                return;
            Player.InputPackage input;
            Creature body = CreatureRuntime.FlightBody(__instance, out input);
            FlightState state = States.GetValue(__instance, ignored => new FlightState());
            bool jumpPressed = input.jmp && !state.JumpHeld;
            state.JumpHeld = input.jmp;
            if (body.room == null || body.dead || !body.Consious || body.inShortcut
                || body.enteringShortCut.HasValue || body.Submersion > .35f)
            {
                state.Active = false;
                return;
            }
            bool grounded = Array.Exists(body.bodyChunks, chunk => chunk.ContactPoint.y < 0);
            if (grounded)
            {
                state.Active = false;
                state.Stamina = MaxStamina;
            }
            if (jumpPressed && input.pckp && state.Stamina > 0)
            {
                state.Active = true;
                foreach (BodyChunk chunk in body.bodyChunks)
                    chunk.vel.y = Mathf.Max(chunk.vel.y, 6f);
            }

            if (state.Active && --state.Stamina <= 0)
                state.Active = false;
            foreach (BodyChunk chunk in body.bodyChunks)
            {
                if (state.Active)
                {
                    float lift = input.jmp && input.y < 0 ? 0f : input.y > 0 ? 6.5f : 2.4f;
                    chunk.vel.y = Mathf.Lerp(chunk.vel.y, lift, .32f);
                    chunk.vel.x = Mathf.Lerp(chunk.vel.x, input.x * 6f, .20f);
                }
                else if (input.y > 0 && !grounded && chunk.vel.y < -2.4f)
                    chunk.vel.y = Mathf.Lerp(chunk.vel.y, -2.4f, .30f);
            }
        }
    }
}
