using System;
using System.Runtime.CompilerServices;
using BepInEx.Logging;
using HarmonyLib;
using SlugBase;
using SlugBase.DataTypes;
using SlugBase.Features;
using UnityEngine;

namespace SlugcatCreator
{
    internal static class SlugcatCosmetics
    {
        private static readonly ConditionalWeakTable<RoomCamera.SpriteLeaser, Look> Looks =
            new ConditionalWeakTable<RoomCamera.SpriteLeaser, Look>();
        private static readonly ConditionalWeakTable<RoomCamera.SpriteLeaser, object> Disabled =
            new ConditionalWeakTable<RoomCamera.SpriteLeaser, object>();
        private static ManualLogSource log;

        private sealed class Look
        {
            public TriangleMesh[] Wings;
            public TriangleMesh[] Veins;
            public TriangleMesh[] Fur;
            public FSprite[] Fancy;
            public readonly FancyWings.Style[] WingStyles = new FancyWings.Style[FancyWings.LayerCount];
            public bool HasStyle;
            public int NextStyleCheck;
        }

        public static void Register(Harmony harmony, ManualLogSource logger)
        {
            log = logger;
            // DMS pattern-matches the original PlayerGraphics.DrawSprites IL.
            harmony.Patch(AccessTools.Method(typeof(RoomCamera.SpriteLeaser), "Update"),
                postfix: new HarmonyMethod(typeof(SlugcatCosmetics), "DrawOverlay"));
            harmony.Patch(AccessTools.Method(typeof(RoomCamera.SpriteLeaser), "RemoveAllSpritesFromContainer"),
                postfix: new HarmonyMethod(typeof(SlugcatCosmetics), "DetachSprites"));
            harmony.Patch(AccessTools.Method(typeof(RoomCamera.SpriteLeaser), "CleanSpritesAndRemove"),
                postfix: new HarmonyMethod(typeof(SlugcatCosmetics), "CleanSprites"));
        }

        private static Look MakeLook(Creature creature, Player player, RoomCamera.SpriteLeaser leaser)
        {
            bool enabled;
            bool fluffy = creature is Player && WingFlight.Fur.TryGet(player.room.game, out enabled) && enabled;
            bool wings = WingFlight.HasWings(player);
            if (!fluffy && !wings)
                return null;
            var look = new Look {
                Wings = wings ? MakePair(6) : null,
                Veins = wings ? MakePair(4) : null,
                Fur = fluffy ? MakePair(7) : null,
            };
            Looks.Add(leaser, look);
            return look;
        }

        private static TriangleMesh[] MakePair(int vertices)
        {
            var triangles = new TriangleMesh.Triangle[vertices - 2];
            for (int i = 0; i < triangles.Length; i++)
                triangles[i] = new TriangleMesh.Triangle(0, i + 1, i + 2);
            return new[] {
                new TriangleMesh("Futile_White", triangles, false, false),
                new TriangleMesh("Futile_White", triangles, false, false),
            };
        }

        private static void Attach(TriangleMesh[] meshes, FSprite body)
        {
            if (meshes == null || body.container == null)
                return;
            foreach (TriangleMesh mesh in meshes)
            {
                if (mesh.container == body.container)
                    continue;
                body.container.AddChild(mesh);
                mesh.MoveBehindOtherNode(body);
            }
        }

        private static void DetachSprites(RoomCamera.SpriteLeaser __instance)
        {
            Look look;
            if (!Looks.TryGetValue(__instance, out look))
                return;
            foreach (TriangleMesh[] pair in new[] { look.Wings, look.Veins, look.Fur })
            {
                if (pair == null)
                    continue;
                foreach (TriangleMesh mesh in pair)
                    mesh.RemoveFromContainer();
            }
            if (look.Fancy != null)
                foreach (FSprite sprite in look.Fancy)
                    sprite.RemoveFromContainer();
        }

        private static void CleanSprites(RoomCamera.SpriteLeaser __instance)
        {
            DetachSprites(__instance);
            Looks.Remove(__instance);
            Disabled.Remove(__instance);
        }

        private static void DrawOverlay(RoomCamera.SpriteLeaser __instance, float __0, Vector2 __2)
        {
            var graphics = __instance.drawableObject as GraphicsModule;
            Creature creature = graphics == null ? null : graphics.owner as Creature;
            Player player = creature == null ? null : CreatureRuntime.CosmeticOwner(creature);
            object failure;
            if (player == null || player.room == null || creature.room == null || __instance.deleteMeNextFrame
                || __instance.sprites == null || __instance.sprites.Length == 0
                || __instance.sprites[0] == null || Disabled.TryGetValue(__instance, out failure))
                return;

            try
            {
                if (creature is Player)
                    ApplyVariantColors(player, __instance.sprites);
                Look look;
                if (!Looks.TryGetValue(__instance, out look))
                    look = MakeLook(creature, player, __instance);
                if (look == null)
                    return;
                FSprite body = __instance.sprites[0];
                Attach(look.Wings, body);
                Attach(look.Veins, body);
                Attach(look.Fur, body);
                if (look.Wings != null && Time.frameCount >= look.NextStyleCheck)
                {
                    look.NextStyleCheck = Time.frameCount + 15;
                    look.HasStyle = FancyWings.TryStyles(player, look.WingStyles);
                    if (look.HasStyle && look.Fancy == null)
                        look.Fancy = FancyWings.MakePair();
                }
                if (look.Fancy != null)
                    FancyWings.Attach(look.Fancy, body);
                Draw(creature, player, body, look, __0, __2);
            }
            catch (Exception error)
            {
                CleanSprites(__instance);
                Disabled.Add(__instance, new object());
                log.LogError(error);
            }
        }

        private static void ApplyVariantColors(Player player, FSprite[] sprites)
        {
            string variant;
            var game = player.room.game;
            if (!game.IsStorySession || !WingFlight.Variant.TryGet(game, out variant)
                || player.SlugCatClass.value != variant)
                return;
            SlugBaseCharacter campaign;
            ColorSlot[] colors;
            if (!SlugBaseCharacter.TryGet(game.StoryCharacter, out campaign)
                || !PlayerFeatures.CustomColors.TryGet(campaign, out colors) || colors.Length < 2)
                return;
            for (int i = 0; i < Math.Min(9, sprites.Length); i++)
                if (sprites[i] != null)
                    sprites[i].color = colors[0].Default;
            if (sprites.Length > 9 && sprites[9] != null)
                sprites[9].color = colors[1].Default;
        }

        private static void Draw(Creature creature, Player player, FSprite bodySprite, Look look,
            float timeStacker, Vector2 cameraPosition)
        {
            bool visible = bodySprite.isVisible && !creature.inShortcut;
            BodyChunk front = creature.mainBodyChunk;
            BodyChunk back = creature.bodyChunks.Length > 1 ? creature.bodyChunks[1] : front;
            Vector2 chest = Vector2.Lerp(front.lastPos, front.pos, timeStacker);
            Vector2 hips = Vector2.Lerp(back.lastPos, back.pos, timeStacker);
            Vector2 up = (chest - hips).normalized;
            if (up.sqrMagnitude < .01f)
                up = Vector2.up;
            Vector2 side = new Vector2(up.y, -up.x);
            Player slugcat = creature as Player;
            bool pup = slugcat != null && slugcat.playerState != null && slugcat.playerState.isPup;
            bool airborne = WingFlight.IsFlying(player);
            float flutter = airborne ? Mathf.Sin(Time.time * 12f) * .17f : 0f;
            for (int i = 0; i < 2; i++)
            {
                Vector2 outward = side * (i == 0 ? -1f : 1f);
                if (look.Wings != null)
                {
                    Vector2 root = chest - up * 3f + outward * 3f - cameraPosition;
                    Vector2 axis = (outward * (airborne ? 1f : .45f) + up * (airborne ? .12f + flutter : -.9f)).normalized;
                    Vector2 across = new Vector2(-axis.y, axis.x);
                    float length = airborne ? 24f : 17f;
                    Vector2 tip = root + axis * length;
                    if (look.Fancy != null)
                    {
                        Vector2 backRoot = Vector2.Lerp(hips, chest, pup ? .35f : .55f)
                            + outward * (pup ? 1.5f : 2.5f) - cameraPosition;
                        float span = length * (pup ? .75f : 1f);
                        for (int layer = 0; layer < FancyWings.LayerCount; layer++)
                        {
                            FSprite sprite = look.Fancy[layer * 2 + i];
                            if (look.HasStyle)
                                FancyWings.Draw(sprite, look.WingStyles[layer], backRoot, axis, span,
                                    i == 0 ? -1f : 1f, visible);
                            else
                                sprite.isVisible = false;
                        }
                    }
                    bool showLeaves = visible && !look.HasStyle;
                    Paint(look.Wings[i], showLeaves, new Color(.40f, .62f, .25f),
                        root, root + axis * 7f + across * 4f, root + axis * 14f + across * 5f,
                        tip, root + axis * 14f - across * 5f, root + axis * 7f - across * 3f);
                    Paint(look.Veins[i], showLeaves, new Color(.72f, .82f, .45f),
                        root + across * .5f, tip + across * .3f, tip - across * .3f, root - across * .5f);
                }
                if (look.Fur != null)
                {
                    Vector2 root = chest + outward * 4f - cameraPosition;
                    Paint(look.Fur[i], visible, bodySprite.color,
                        root - up * 5f, root + up * 5f, root + outward * 6f + up * 4f,
                        root + outward * 4f + up, root + outward * 8f - up * 2f,
                        root + outward * 4f - up * 3f, root + outward * 6f - up * 6f);
                }
            }
        }

        private static void Paint(TriangleMesh mesh, bool visible, Color color,
            params Vector2[] points)
        {
            mesh.isVisible = visible;
            if (!visible)
                return;
            mesh.color = color;
            for (int i = 0; i < points.Length; i++)
                mesh.MoveVertice(i, points[i]);
        }
    }
}
