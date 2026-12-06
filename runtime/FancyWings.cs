using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using BepInEx.Logging;
using HarmonyLib;
using SlugBase;
using UnityEngine;

namespace SlugcatCreator
{
    internal static class FancyWings
    {
        private const string LegacySlot = "SCCREATOR_WINGS";
        private const string WingcatSheet = "sccreator.wing.wingcat";
        internal const int LayerCount = 3;
        private static readonly string[] Slots = { "SCCREATOR_WING_LOWER", "SCCREATOR_WING_UPPER", "SCCREATOR_WING_BONE" };
        private static readonly string[] LayerNames = { "Wing lower", "Wing upper", "Wing frame" };
        private static readonly string[] WingcatElements = { "wingcatfeatherbottom9", "wingcatfeathertop9", "wingcatbone9" };
        private const string DefaultSheet = "rainworld.default";
        private const string EmptySheet = "dressmyslugcat.empty";
        private static readonly string[] Names = { "Leaf", "Feather", "Bat", "Dragonfly", "Moth" };
        private static readonly FAtlasElement[,] Elements = new FAtlasElement[Names.Length, LayerCount];
        private static readonly FAtlasElement[,] TintElements = new FAtlasElement[Names.Length, LayerCount];
        private static readonly FAtlasElement[] Original = new FAtlasElement[LayerCount];
        private static readonly object[] Definitions = new object[LayerCount];
        private static Bindings api;
        private static ManualLogSource log;
        private static bool failed;
        private static readonly ConditionalWeakTable<object, FSprite[]> Previews =
            new ConditionalWeakTable<object, FSprite[]>();

        private sealed class Bindings
        {
            public Type Sheet, Definition;
            public FieldInfo Definitions, Sheets, Eligible, MenuNames, Selected, PlayerIndex,
                DummyOwner, DummySprites, SheetId, Elements, Trimmed, Available;
            public MethodInfo UpdateDefaults, Trim, Lookup, CustomSprite, FindSheet, SpriteSheet, Color;
        }

        internal struct Style
        {
            public FAtlasElement Element;
            public Color Tint;
            public bool Hidden;
            public bool IsWingcat;
        }

        internal static void Register(Harmony harmony, ManualLogSource logger)
        {
            log = logger;
            Type plugin = AccessTools.TypeByName("DressMySlugcat.Plugin");
            if (plugin == null)
                return;
            try
            {
                var assembly = plugin.Assembly;
                Type definitions = assembly.GetType("DressMySlugcat.SpriteDefinitions", true);
                Type sheet = assembly.GetType("DressMySlugcat.SpriteSheet", true);
                Type menu = assembly.GetType("DressMySlugcat.FancyMenu", true);
                Type dummy = assembly.GetType("DressMySlugcat.PlayerGraphicsDummy", true);
                Type customization = assembly.GetType("DressMySlugcat.Customization", true);
                Type sprite = assembly.GetType("DressMySlugcat.CustomSprite", true);
                Type slot = definitions.GetNestedType("AvailableSprite");
                api = new Bindings {
                    Sheet = sheet, Definition = slot, Definitions = AccessTools.Field(definitions, "AvailableSprites"),
                    Sheets = AccessTools.Field(plugin, "SpriteSheets"), Eligible = AccessTools.Field(slot, "Slugcats"),
                    MenuNames = AccessTools.Field(menu, "slugcatNames"), Selected = AccessTools.Field(menu, "selectedSlugcat"),
                    PlayerIndex = AccessTools.Field(menu, "selectedPlayerIndex"), DummyOwner = AccessTools.Field(dummy, "owner"),
                    DummySprites = AccessTools.Field(dummy, "Sprites"), SheetId = AccessTools.Field(sprite, "SpriteSheetID"),
                    Elements = AccessTools.Field(sheet, "Elements"), Trimmed = AccessTools.Field(sheet, "TrimmedElements"),
                    Available = AccessTools.Field(sheet, "AvailableSpriteNames"),
                    UpdateDefaults = AccessTools.Method(sheet, "UpdateDefaults"),
                    Trim = AccessTools.Method(sheet, "TrimElement"),
                    Lookup = AccessTools.Method(customization, "For", new[] { typeof(string), typeof(int), typeof(bool) }),
                    CustomSprite = AccessTools.Method(customization, "CustomSprite", new[] { typeof(string), typeof(bool) }),
                    FindSheet = AccessTools.Method(sheet, "Get", new[] { typeof(string) }),
                    SpriteSheet = AccessTools.PropertyGetter(sprite, "SpriteSheet"),
                    Color = AccessTools.PropertyGetter(sprite, "Color"),
                };
                Patch(harmony, assembly.GetType("DressMySlugcat.Hooks.AtlasHooks", true), "LoadAtlases", "AfterAtlasLoad");
                Patch(harmony, menu, "UpdateControls", "BeforeControls", true);
                Patch(harmony, dummy, "UpdateSprites", "UpdatePreview");
                Patch(harmony, dummy, "UpdateSpritePositions", "UpdatePreview");
                Patch(harmony, dummy, "AddToContainer", "UpdatePreview");
            }
            catch (Exception error)
            {
                Disable(error);
            }
        }

        private static void Patch(Harmony harmony, Type type, string target, string callback, bool before = false)
        {
            var hook = new HarmonyMethod(typeof(FancyWings), callback);
            harmony.Patch(AccessTools.Method(type, target), prefix: before ? hook : null,
                postfix: before ? null : hook);
        }

        private static void Disable(Exception error)
        {
            if (failed)
                return;
            failed = true;
            log.LogWarning("Get Fancy wing integration: " + error);
        }

        private static void AfterAtlasLoad()
        {
            if (failed)
                return;
            try { EnsureRegistered(); }
            catch (Exception error) { Disable(error); }
        }

        private static bool HasWings(string campaign)
        {
            SlugBaseCharacter character;
            bool enabled;
            return campaign != null && campaign.StartsWith("sccreator_", StringComparison.Ordinal)
                && SlugBaseCharacter.TryGet(new SlugcatStats.Name(campaign, false), out character)
                && WingFlight.Wings.TryGet(character, out enabled) && enabled;
        }

        private static void BeforeControls(object __instance)
        {
            if (failed)
                return;
            try
            {
                EnsureRegistered();
                var campaigns = new List<string> { LegacySlot };
                foreach (string campaign in (IEnumerable<string>)api.MenuNames.GetValue(__instance))
                    if (HasWings(campaign))
                        campaigns.Add(campaign);
                foreach (object definition in Definitions)
                {
                    var eligible = (List<string>)api.Eligible.GetValue(definition);
                    eligible.Clear();
                    eligible.AddRange(campaigns);
                }
            }
            catch (Exception error) { Disable(error); }
        }

        private static void EnsureRegistered()
        {
            if (Definitions[0] == null)
            {
                for (int layer = 0; layer < LayerCount; layer++)
                {
                    for (int i = 0; i < Names.Length; i++)
                    {
                        string element = ElementName(layer) + (i == 0 ? "" : Names[i]);
                        Elements[i, layer] = Futile.atlasManager.LoadAtlasFromTexture(element,
                            WingArtwork.Make(i, layer), false).elements[0];
                        TintElements[i, layer] = Futile.atlasManager.LoadAtlasFromTexture(element + "Tint",
                            WingArtwork.Make(i, layer, true), false).elements[0];
                    }
                    if (Elements[0, layer].name != ElementName(layer))
                        throw new InvalidOperationException("The default wing atlas element has an unexpected name.");
                }
                for (int layer = 0; layer < LayerCount; layer++)
                {
                    object definition = Activator.CreateInstance(api.Definition);
                    AccessTools.Field(api.Definition, "Name").SetValue(definition, Slots[layer]);
                    AccessTools.Field(api.Definition, "Description").SetValue(definition, LayerNames[layer]);
                    AccessTools.Field(api.Definition, "GallerySprite").SetValue(definition, ElementName(layer));
                    ((List<string>)api.Eligible.GetValue(definition)).Add(LegacySlot);
                    ((List<string>)AccessTools.Field(api.Definition, "RequiredSprites").GetValue(definition)).Add(ElementName(layer));
                    ((IList)api.Definitions.GetValue(null)).Add(definition);
                    Definitions[layer] = definition;
                }
                api.UpdateDefaults.Invoke(null, null);
            }

            for (int i = 0; i < Names.Length; i++)
            {
                int shape = i;
                AddSheet("sccreator.wing." + Names[i].ToLowerInvariant(), Names[i], "Slugcat Creator",
                    layer => Elements[shape, layer]);
            }
            if (api.FindSheet.Invoke(null, new object[] { WingcatSheet }) == null)
            {
                try
                {
                    if (LoadWingcat())
                        AddSheet(WingcatSheet, "Wingcat Original", "Wingcat Rising", layer => Original[layer]);
                }
                catch (Exception error) { log.LogWarning("Wingcat gallery: " + error.Message); }
            }
        }

        private static string ElementName(int layer) { return "SCCreatorWingLayer" + layer; }

        private static void AddSheet(string id, string name, string author, Func<int, FAtlasElement> getElement)
        {
            if (api.FindSheet.Invoke(null, new object[] { id }) != null)
                return;
            object sheet = Activator.CreateInstance(api.Sheet);
            AccessTools.Field(api.Sheet, "ID").SetValue(sheet, id);
            AccessTools.Field(api.Sheet, "Name").SetValue(sheet, name);
            AccessTools.Field(api.Sheet, "Author").SetValue(sheet, author);
            for (int layer = 0; layer < LayerCount; layer++)
            {
                string key = ElementName(layer);
                FAtlasElement element = getElement(layer);
                ((IDictionary)api.Elements.GetValue(sheet))[key] = element;
                object thumbnail;
                try { thumbnail = api.Trim.Invoke(null, new object[] { element }); }
                catch (TargetInvocationException)
                {
                    if (id != WingcatSheet)
                        throw;
                    thumbnail = element;
                }
                ((IDictionary)api.Trimmed.GetValue(sheet))[key] = thumbnail;
                ((IList)api.Available.GetValue(sheet)).Add(Slots[layer]);
            }
            ((IList)api.Sheets.GetValue(null)).Add(sheet);
        }

        private static bool LoadWingcat()
        {
            const string atlas = "atlases/wingcatwing";
            if (!File.Exists(AssetManager.ResolveFilePath(atlas + ".png"))
                || !File.Exists(AssetManager.ResolveFilePath(atlas + ".txt")))
                return false;
            try
            {
                Futile.atlasManager.LoadAtlas(atlas);
                for (int layer = 0; layer < LayerCount; layer++)
                    Original[layer] = Futile.atlasManager.GetElementWithName(WingcatElements[layer]);
                return true;
            }
            catch (Exception error)
            {
                log.LogWarning("Wingcat atlas: " + error.Message);
                return false;
            }
        }

        internal static bool TryStyles(Player player, Style[] styles)
        {
            var game = player.room == null ? null : player.room.game;
            return game != null && game.IsStorySession && player.playerState != null
                && TryStyles(game.StoryCharacter.value, player.playerState.playerNumber, styles);
        }

        private static bool TryStyles(string campaign, int player, Style[] styles)
        {
            if (failed || Definitions[0] == null)
                return false;
            try
            {
                object item = api.Lookup.Invoke(null, new object[] { campaign, player, false });
                object old = item == null ? null : api.CustomSprite.Invoke(item, new object[] { LegacySlot, false });
                for (int layer = 0; layer < LayerCount; layer++)
                    styles[layer] = ReadLayer(item, old, layer);
                return true;
            }
            catch (Exception error) { Disable(error); return false; }
        }

        private static Style ReadLayer(object item, object legacy, int layer)
        {
            var style = new Style { Element = Elements[0, layer], Tint = Color.white };
            object custom = item == null ? null : api.CustomSprite.Invoke(item, new object[] { Slots[layer], false });
            custom = custom ?? legacy;
            if (custom == null)
                return style;
            string id = api.SheetId.GetValue(custom) as string;
            style.Hidden = id == EmptySheet;
            object sheet = api.SpriteSheet.Invoke(custom, null);
            if (!style.Hidden && id != DefaultSheet && sheet != null)
            {
                var elements = (IDictionary)api.Elements.GetValue(sheet);
                style.Element = elements[ElementName(layer)] as FAtlasElement ?? style.Element;
                style.IsWingcat = id == WingcatSheet;
            }
            var color = (Color)api.Color.Invoke(custom, null);
            if (color.a > 0f)
            {
                style.Tint = color;
                for (int shape = 0; shape < Names.Length; shape++)
                    if (style.Element == Elements[shape, layer])
                        style.Element = TintElements[shape, layer];
            }
            return style;
        }

        private static void UpdatePreview(object __instance)
        {
            if (failed || Definitions[0] == null)
                return;
            try
            {
                object owner = api.DummyOwner.GetValue(__instance);
                string campaign = api.Selected.GetValue(owner) as string;
                var sprites = (FSprite[])api.DummySprites.GetValue(__instance);
                FSprite body = sprites[0];
                FSprite hips = sprites[1];
                FSprite[] pair;
                var styles = new Style[LayerCount];
                if (body.container == null || !HasWings(campaign)
                    || !TryStyles(campaign, (int)api.PlayerIndex.GetValue(owner), styles))
                {
                    if (Previews.TryGetValue(__instance, out pair))
                        foreach (FSprite sprite in pair)
                            sprite.isVisible = false;
                    return;
                }
                pair = Previews.GetValue(__instance, ignored => MakePair());
                Attach(pair, body);
                Vector2 back = Vector2.Lerp(new Vector2(hips.x, hips.y),
                    new Vector2(body.x, body.y), .35f);
                for (int i = 0; i < pair.Length; i++)
                {
                    float side = i % 2 == 0 ? -1f : 1f;
                    Draw(pair[i], styles[i / 2], back + new Vector2(side * 2f, 0f),
                        new Vector2(side, .36f), 25f, side, true);
                }
            }
            catch (Exception error) { Disable(error); }
        }

        internal static FSprite[] MakePair()
        {
            var sprites = new FSprite[LayerCount * 2];
            for (int i = 0; i < sprites.Length; i++)
                sprites[i] = new FSprite("Futile_White");
            return sprites;
        }

        internal static void Attach(FSprite[] pair, FSprite body)
        {
            if (body.container == null)
                return;
            foreach (FSprite sprite in pair)
                if (sprite.container != body.container)
                {
                    body.container.AddChild(sprite);
                    sprite.MoveBehindOtherNode(body);
                }
        }

        internal static void Draw(FSprite sprite, Style style, Vector2 root, Vector2 axis,
            float length, float side, bool visible)
        {
            sprite.isVisible = visible && !style.Hidden;
            if (!sprite.isVisible)
                return;
            sprite.element = style.Element;
            sprite.color = style.Tint;
            sprite.anchorX = style.IsWingcat ? .5f : .08f;
            sprite.anchorY = .5f;
            sprite.SetPosition(root);
            sprite.rotation = -Mathf.Atan2(axis.y, axis.x) * Mathf.Rad2Deg;
            float scale = length / Mathf.Max(1f, style.Element.sourceSize.x)
                / (style.IsWingcat ? .37f : .86f);
            sprite.scaleX = style.IsWingcat ? -scale : scale;
            // Wingcat's extended frame has its feathers above the spar in atlas
            // coordinates. Flip across the span so they trail below it on both sides.
            sprite.scaleY = scale * side * (style.IsWingcat ? -1f : 1f);
        }
    }
}
