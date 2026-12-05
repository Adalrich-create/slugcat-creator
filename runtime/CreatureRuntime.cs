using System;
using System.Runtime.CompilerServices;
using BepInEx;
using HarmonyLib;
using RWCustom;
using SlugBase.Features;
using UnityEngine;

namespace SlugcatCreator
{
    [BepInPlugin(Id, "Slugcat Creator Creature Runtime", "0.6.1")]
    [BepInDependency("slime-cubed.slugbase")]
    [BepInDependency("dressmyslugcat", BepInDependency.DependencyFlags.SoftDependency)]
    public sealed class CreatureRuntime : BaseUnityPlugin
    {
        public const string Id = "sccreator.creature-runtime";

        private static readonly GameFeature<bool> PlayScavenger =
            FeatureTypes.GameBool("sccreator/play_scavenger");
        private static readonly GameFeature<string> PlaySpecies =
            FeatureTypes.GameString("sccreator/species");

        private static readonly ConditionalWeakTable<Player, Possession> Players =
            new ConditionalWeakTable<Player, Possession>();

        private static BepInEx.Logging.ManualLogSource log;

        private void OnEnable()
        {
            log = Logger;
            var harmony = new Harmony(Id);
            try
            {
                SlugcatCosmetics.Register(harmony, Logger);
                DressMySlugcatCompatibility.Register(harmony, Logger);
                WingFlight.Register(harmony);
                harmony.Patch(
                    AccessTools.Method(typeof(Player), "Update"),
                    prefix: new HarmonyMethod(typeof(CreatureRuntime), "BeforePlayerUpdate"));
                harmony.Patch(
                    AccessTools.Method(typeof(Player), "Destroy"),
                    prefix: new HarmonyMethod(typeof(CreatureRuntime), "BeforePlayerDestroy"));
                harmony.Patch(
                    AccessTools.Method(typeof(Creature), "SuckedIntoShortCut"),
                    prefix: new HarmonyMethod(typeof(CreatureRuntime), "BeforeCreatureShortcut"));
                harmony.Patch(
                    AccessTools.Method(typeof(Creature), "SpitOutOfShortCut"),
                    postfix: new HarmonyMethod(typeof(CreatureRuntime), "AfterCreatureShortcut"));
                harmony.Patch(
                    AccessTools.Method(typeof(Creature), "SafariControlInputUpdate"),
                    postfix: new HarmonyMethod(typeof(CreatureRuntime), "MapCreatureActions"));
                harmony.Patch(
                    AccessTools.Method(typeof(RoomCamera.SpriteLeaser), "Update"),
                    prefix: new HarmonyMethod(typeof(CreatureRuntime), "HidePlayerSprites"));
                harmony.Patch(
                    AccessTools.Method(typeof(ScavengerAI), "IUseARelationshipTracker.UpdateDynamicRelationship"),
                    prefix: new HarmonyMethod(typeof(CreatureRuntime), "IgnorePlayerScavenger"));
            }
            catch (Exception error)
            {
                harmony.UnpatchSelf();
                Logger.LogError(error);
            }
        }

        private sealed class Possession
        {
            public Creature Body;
            public Player.PlayerController PreviousController;
            public bool[] PreviousCollisions;
            public bool CarryingThroughShortcut;
            public bool Disabled;
            public int EatDelay;
            public Player.InputPackage RawInput;
            public IntVector2? PendingStoryShortcut;
            public bool AwaitingStoryShortcut;
            public Room ExitRoom;
            public IntVector2 ExitTile;
        }

        internal static Player CosmeticOwner(Creature body)
        {
            Player player;
            if (ControlledBodies.TryGetValue(body.abstractCreature, out player))
                return player;
            player = body as Player;
            Possession state;
            return player != null && (!Players.TryGetValue(player, out state) || state.Body == null)
                ? player : null;
        }

        internal static Creature FlightBody(Player player, out Player.InputPackage input)
        {
            Possession state;
            if (Players.TryGetValue(player, out state) && state.Body != null)
            {
                input = state.RawInput;
                return state.Body;
            }
            input = player.input == null ? default(Player.InputPackage) : player.input[0];
            return player;
        }

        private sealed class InactiveController : Player.PlayerController
        {
            private readonly Player player;
            private readonly Creature creature;

            public InactiveController(Player player, Creature creature)
            {
                this.player = player;
                this.creature = creature;
            }

            public override Player.InputPackage GetInput()
            {
                var input = creature.inputWithDiagonals.GetValueOrDefault();
                // Story still handles the map and the down input used to sleep.
                return new Player.InputPackage(input.gamePad, input.controllerType,
                    0, player.room != null && player.room.abstractRoom.shelter
                        ? Math.Min(input.y, 0) : 0,
                    false, false, false, input.mp, false);
            }
        }

        private static readonly ConditionalWeakTable<AbstractCreature, Player> ControlledBodies =
            new ConditionalWeakTable<AbstractCreature, Player>();

        private static CreatureTemplate.Type CampaignSpecies(RainWorldGame game)
        {
            string species;
            if (PlaySpecies.TryGet(game, out species))
            {
                switch (species)
                {
                    case "pink_lizard": return CreatureTemplate.Type.PinkLizard;
                    case "blue_lizard": return CreatureTemplate.Type.BlueLizard;
                    case "scavenger": return CreatureTemplate.Type.Scavenger;
                    default:
                        var native = new CreatureTemplate.Type(species, false);
                        return native.Index >= 0 && native != CreatureTemplate.Type.Slugcat
                            ? native : null;
                }
            }
            bool scavenger;
            return PlayScavenger.TryGet(game, out scavenger) && scavenger
                ? CreatureTemplate.Type.Scavenger : null;
        }

        private static void BeforePlayerUpdate(Player __instance, bool __0)
        {
            Player player = __instance;
            Room room = player.room;
            if (room == null || !room.game.IsStorySession || !ModManager.MSC
                || player.playerState == null
                || player.playerState.playerNumber != 0)
                return;
            CreatureTemplate.Type species = CampaignSpecies(room.game);
            if (species == null)
                return;

            Possession state = Players.GetValue(player, ignored => new Possession());
            if (state.Disabled)
                return;
            try
            {
                Creature body = state.Body;
                // Keep the body visible during the death sequence.
                if (player.dead)
                {
                    if (body != null && !body.dead)
                        body.Die();
                    return;
                }
                if (body != null && state.PendingStoryShortcut.HasValue)
                {
                    IntVector2 entrance = state.PendingStoryShortcut.Value;
                    state.PendingStoryShortcut = null;
                    if (body.room == room && !player.inShortcut)
                    {
                        CarryThroughShortcut(player, state);
                        Release(player, state);
                        state.AwaitingStoryShortcut = true;
                        player.enteringShortCut = entrance;
                        return;
                    }
                }
                if (body != null)
                    player.enteringShortCut = null;
                if (player.inShortcut || player.enteringShortCut.HasValue || !room.readyForAI)
                {
                    Release(player, state);
                    return;
                }
                if (body != null && body.dead)
                {
                    player.Die();
                    return;
                }
                // A native tunnel can move the creature within this room without rebuilding it.
                if (body != null && body.inShortcut)
                    return;
                if (body != null && (body.room != room || body.slatedForDeletetion))
                {
                    Release(player, state);
                    return;
                }
                if (body == null)
                {
                    Spawn(player, state, species);
                    body = state.Body;
                    state.AwaitingStoryShortcut = false;
                    if (state.ExitRoom == room)
                        PlaceAtShortcutExit(body, player, state.ExitTile);
                    state.ExitRoom = null;
                    if (state.CarryingThroughShortcut)
                    {
                        TransferGrasps(player, body);
                        state.CarryingThroughShortcut = false;
                    }
                }

                for (int i = 0; i < player.bodyChunks.Length; i++)
                {
                    BodyChunk chunk = player.bodyChunks[i];
                    BodyChunk source = body.bodyChunks[Math.Min(i, body.bodyChunks.Length - 1)];
                    chunk.pos = source.pos;
                    chunk.lastPos = source.lastPos;
                    chunk.vel = source.vel;
                }
                EatFood(player, state, __0);
            }
            catch (Exception error)
            {
                state.Disabled = true;
                log.LogError(error);
                Release(player, state);
            }
        }

        private static bool BeforeCreatureShortcut(Creature __instance, IntVector2 __0, bool __1)
        {
            Player player;
            Possession state;
            Room room = __instance.room;
            var proxy = __instance as Player;
            if (proxy != null && Players.TryGetValue(proxy, out state) && state.Body != null)
                return CancelShortcut(proxy);

            if (__1 || room == null || !ControlledBodies.TryGetValue(__instance.abstractCreature, out player)
                || !Players.TryGetValue(player, out state) || state.Body != __instance)
                return true;

            if (room.shortcutsIndex == null || Array.IndexOf(room.shortcutsIndex, __0) < 0)
                return CancelShortcut(__instance);

            ShortcutData shortcut = room.shortcutData(__0);
            ShortcutData.Type type = shortcut.shortCutType;
            if (type == ShortcutData.Type.NPCTransportation)
            {
                WorldCoordinate destination = __instance.NPCTransportationDestination;
                if (destination.room == room.abstractRoom.index && destination.TileDefined
                    && destination.Tile != __0 && Array.IndexOf(room.shortcutsIndex, destination.Tile) >= 0
                    && room.shortcutData(destination.Tile).shortCutType == ShortcutData.Type.NPCTransportation)
                    return true;
            }
            if (player.room == room && !player.inShortcut
                && (type == ShortcutData.Type.Normal || IsConnectedRoomExit(room, shortcut)))
            {
                // Hand off on the player's update so the creature finishes its current update intact.
                state.PendingStoryShortcut = __0;
                return CancelShortcut(__instance);
            }

            // Dens, dead ends, and unpaired NPC entrances have no playable arrival point.
            return CancelShortcut(__instance);
        }

        private static bool IsConnectedRoomExit(Room room, ShortcutData shortcut)
        {
            int[] connections = room.abstractRoom.connections;
            return shortcut.shortCutType == ShortcutData.Type.RoomExit && connections != null
                && shortcut.destNode >= 0 && shortcut.destNode < connections.Length
                && connections[shortcut.destNode] >= 0;
        }

        private static void AfterCreatureShortcut(Creature __instance, IntVector2 __0, Room __1)
        {
            Possession state;
            var proxy = __instance as Player;
            if (proxy == null || !Players.TryGetValue(proxy, out state) || !state.AwaitingStoryShortcut)
                return;
            state.AwaitingStoryShortcut = false;
            state.ExitRoom = __1;
            state.ExitTile = __0;
        }

        private static void PlaceAtShortcutExit(Creature body, Player player, IntVector2 exit)
        {
            // The body is already in the room. Skip the engine's connected-object placement pass.
            foreach (BodyChunk chunk in body.bodyChunks)
            {
                chunk.HardSetPosition(player.mainBodyChunk.pos);
                chunk.vel = player.mainBodyChunk.vel;
            }
            body.SpitOutOfShortCut(exit, player.room, false);
        }

        private static bool CancelShortcut(Creature creature)
        {
            creature.enteringShortCut = null;
            return false;
        }

        private enum AttackInput { Native, Take, Jump, Lizard }

        private static AttackInput ChooseAttackInput(Creature creature)
        {
            if (creature is Lizard)
                return AttackInput.Lizard;
            CreatureTemplate template = creature.Template;
            switch (template.throwAction)
            {
                case "Throw":
                case "Harpoon":
                case "Click":
                case "Spray Ink":
                    return AttackInput.Native;
            }
            switch (template.pickupAction)
            {
                case "Bite":
                case "Grab/Shock":
                case "Skewer":
                case "Chomp":
                case "Attach":
                case "Burrow/Attach":
                case "Consume":
                case "Snatch":
                case "Snip":
                    return AttackInput.Take;
            }
            switch (template.jumpAction)
            {
                case "Pounce":
                case "Bash":
                case "Spit":
                case "Lunge":
                case "Cannonball":
                    return AttackInput.Jump;
                default:
                    return AttackInput.Native;
            }
        }

        private static void MapCreatureActions(Creature __instance)
        {
            Player player;
            Possession state;
            if (!ControlledBodies.TryGetValue(__instance.abstractCreature, out player)
                || !Players.TryGetValue(player, out state) || state.Body != __instance)
                return;
            state.RawInput = __instance.inputWithDiagonals.GetValueOrDefault();
            if (!__instance.inputWithDiagonals.HasValue)
                return;
            AttackInput action = ChooseAttackInput(__instance);
            if (action == AttackInput.Native)
                return;
            int vertical = state.RawInput.y;
            __instance.inputWithDiagonals = MapAttack(state.RawInput, action, vertical);
            if (__instance.inputWithoutDiagonals.HasValue)
                __instance.inputWithoutDiagonals =
                    MapAttack(__instance.inputWithoutDiagonals.Value, action, vertical);
        }

        private static Player.InputPackage MapAttack(Player.InputPackage input, AttackInput action,
            int vertical)
        {
            bool attack = input.thrw;
            if (action == AttackInput.Lizard)
            {
                input.pckp = attack && vertical == 0;
                input.jmp |= attack && vertical > 0;
                input.thrw = attack && vertical < 0;
            }
            else if (action != AttackInput.Native && attack && vertical >= 0)
            {
                input.pckp |= action == AttackInput.Take;
                input.jmp |= action == AttackInput.Jump;
                input.thrw = false;
            }
            return input;
        }

        private static bool CanEat(Player player, PhysicalObject item)
        {
            IPlayerEdible edible = item as IPlayerEdible;
            if (edible == null || !edible.Edible || edible.FoodPoints <= 0
                || item.slatedForDeletetion || item is Creature || item is SSOracleSwarmer)
                return false;
            SlugBase.DataTypes.Diet diet;
            return !PlayerFeatures.Diet.TryGet(player, out diet) || diet.GetFoodMultiplier(item) > 0;
        }

        private static void EatFood(Player player, Possession state, bool evenUpdate)
        {
            Creature body = state.Body;
            var input = state.RawInput;
            if (!input.pckp || input.x != 0 || input.jmp || input.thrw
                || player.FoodInStomach >= player.MaxFoodInStomach)
            {
                state.EatDelay = 0;
                return;
            }
            if (++state.EatDelay < 20)
                return;
            state.EatDelay = 0;

            int proxySlot = Array.FindIndex(player.grasps, slot => slot == null);
            if (proxySlot < 0)
                return;
            Creature.Grasp held = body.grasps == null ? null : Array.Find(body.grasps,
                grip => grip != null && CanEat(player, grip.grabbed));
            PhysicalObject food = held == null ? NearbyFood(player, body) : held.grabbed;
            if (food == null)
                return;

            if (held != null)
                held.Release();
            try
            {
                if (player.Grab(food, proxySlot, held == null ? 0 : held.chunkGrabbed,
                    Creature.Grasp.Shareability.CanNotShare, 1f, false, false))
                {
                    // The native bite calls Player.ObjectEaten and credits the Story HUD.
                    ((IPlayerEdible)food).BitByPlayer(player.grasps[proxySlot], evenUpdate);
                }
            }
            finally
            {
                if (player.grasps[proxySlot] != null && player.grasps[proxySlot].grabbed == food)
                    player.grasps[proxySlot].Release();
                if (held != null && !food.slatedForDeletetion && food.room == body.room)
                    body.Grab(food, held.graspUsed, held.chunkGrabbed,
                        held.shareability, held.dominance, false, held.pacifying);
            }
        }

        private static PhysicalObject NearbyFood(Player player, Creature body)
        {
            PhysicalObject nearest = null;
            float distance = 25f * 25f;
            foreach (var layer in body.room.physicalObjects)
            {
                foreach (PhysicalObject item in layer)
                {
                    if (item.grabbedBy.Count != 0 || !CanEat(player, item))
                        continue;
                    float candidate = (item.firstChunk.pos - body.mainBodyChunk.pos).sqrMagnitude;
                    if (candidate < distance)
                    {
                        nearest = item;
                        distance = candidate;
                    }
                }
            }
            return nearest;
        }

        private static void CarryThroughShortcut(Player player, Possession state)
        {
            if (state.Body.room != player.room)
                return;
            // Rain World takes a player's grasped objects through the shortcut with it.
            state.CarryingThroughShortcut = TransferGrasps(state.Body, player);
        }

        private static bool TransferGrasps(Creature source, Creature destination)
        {
            if (source.grasps == null || destination.grasps == null)
                return false;
            bool transferred = false;
            for (int sourceSlot = 0; sourceSlot < source.grasps.Length; sourceSlot++)
            {
                Creature.Grasp grasp = source.grasps[sourceSlot];
                if (grasp == null || grasp.grabbed.room != destination.room
                    || grasp.grabbed.slatedForDeletetion)
                    continue;

                int destinationSlot = Array.FindIndex(destination.grasps, slot => slot == null);
                if (destinationSlot < 0)
                    break;

                // Release the original grip without the Scavenger's throw-on-drop physics.
                grasp.Release();
                if (destination.Grab(grasp.grabbed, destinationSlot, grasp.chunkGrabbed,
                    grasp.shareability, grasp.dominance, false, grasp.pacifying))
                    transferred = true;
                else
                    source.Grab(grasp.grabbed, sourceSlot, grasp.chunkGrabbed,
                        grasp.shareability, grasp.dominance, false, grasp.pacifying);
            }
            return transferred;
        }

        private static void BeforePlayerDestroy(Player __instance)
        {
            Possession state;
            if (Players.TryGetValue(__instance, out state))
                Release(__instance, state);
        }

        private static void Spawn(Player player, Possession state, CreatureTemplate.Type species)
        {
            Room room = player.room;
            World world = room.world;
            EntityID id = room.game.GetNewID();
            // The engine uses this seed for graphics and personality.
            // Keep the engine entity ID unique while reusing the look across rooms.
            id.setAltSeed(AppearanceSeed(room.game.GetStorySession.saveStateNumber.value,
                player.playerState.playerNumber));
            AbstractCreature creature = new AbstractCreature(
                world, StaticWorld.GetCreatureTemplate(species), null,
                player.abstractCreature.pos, id);
            room.abstractRoom.AddEntity(creature);
            try
            {
                creature.RealizeInRoom();
                state.Body = creature.realizedCreature;
                if (state.Body == null)
                    throw new InvalidOperationException("The controlled creature did not enter the room.");
                ControlledBodies.Add(creature, player);
                creature.controlled = true;
                state.PreviousController = player.controller;
                state.PreviousCollisions = new bool[player.bodyChunks.Length];
                for (int i = 0; i < player.bodyChunks.Length; i++)
                {
                    state.PreviousCollisions[i] = player.bodyChunks[i].collideWithObjects;
                    player.bodyChunks[i].collideWithObjects = false;
                }
                player.controller = new InactiveController(player, state.Body);
            }
            catch
            {
                if (state.Body == null)
                {
                    if (creature.realizedCreature != null)
                        creature.realizedCreature.Destroy();
                    creature.Room.RemoveEntity(creature);
                }
                throw;
            }
        }

        private static int AppearanceSeed(string campaignId, int playerNumber)
        {
            unchecked
            {
                uint seed = 2166136261;
                foreach (char character in campaignId)
                    seed = (seed ^ character) * 16777619;
                seed = (seed ^ (uint)playerNumber) * 16777619;
                return (int)(seed & int.MaxValue);
            }
        }

        private static void Release(Player player, Possession state)
        {
            if (state.Body == null)
                return;
            Creature body = state.Body;
            state.Body = null;
            state.RawInput = default(Player.InputPackage);
            state.EatDelay = 0;
            if (state.PreviousCollisions != null)
            {
                player.controller = state.PreviousController;
                for (int i = 0; i < player.bodyChunks.Length; i++)
                    player.bodyChunks[i].collideWithObjects = state.PreviousCollisions[i];
                state.PreviousCollisions = null;
            }
            AbstractCreature creature = body.abstractCreature;
            ControlledBodies.Remove(creature);
            creature.controlled = false;
            body.LoseAllGrasps();
            body.Destroy();
            if (creature.Room != null)
                creature.Room.RemoveEntity(creature);
        }

        private static void HidePlayerSprites(
            RoomCamera.SpriteLeaser __instance, ref Vector2 __2)
        {
            var graphics = __instance.drawableObject as PlayerGraphics;
            Player player = graphics == null ? null : graphics.owner as Player;
            Possession state;
            if (player == null || !Players.TryGetValue(player, out state) || state.Body == null)
                return;
            __2 += new Vector2(100000f, 100000f);
        }

        private static bool IgnorePlayerScavenger(
            RelationshipTracker.DynamicRelationship __0, ref CreatureTemplate.Relationship __result)
        {
            AbstractCreature target = __0.trackerRep.representedCreature;
            Player controller;
            Player player = target.realizedCreature as Player;
            Possession state;
            if (!(target.realizedCreature is Scavenger
                  && ControlledBodies.TryGetValue(target, out controller))
                && (player == null || !Players.TryGetValue(player, out state) || !(state.Body is Scavenger)))
                return true;

            __result = new CreatureTemplate.Relationship(CreatureTemplate.Relationship.Type.Ignores, 0f);
            return false;
        }
    }
}
