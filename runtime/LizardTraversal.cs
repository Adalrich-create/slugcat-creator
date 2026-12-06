using RWCustom;
using UnityEngine;

namespace SlugcatCreator
{
    internal static class LizardTraversal
    {
        private const float GripSpeed = 4f;
        private const int RegrabDelay = 10;

        internal static void Update(Lizard lizard, Player.InputPackage input, ref bool gripping,
            ref bool jumpHeld, ref int regrabDelay)
        {
            bool jumpPressed = input.jmp && !jumpHeld && !input.pckp && !input.thrw;
            jumpHeld = input.jmp;
            Room room = lizard.room;
            if (room == null || !lizard.Consious || lizard.inShortcut
                || lizard.enteringShortCut.HasValue || lizard.Submersion > .5f)
            {
                gripping = false;
                return;
            }

            BodyChunk head = lizard.mainBodyChunk;
            IntVector2 tile = room.GetTilePosition(head.pos);
            if (lizard.shortcutDelay <= 0 && (input.x != 0 || input.y != 0)
                && CreatureRuntime.CanUseStoryEntrance(room, tile))
            {
                IntVector2 outward = room.ShorcutEntranceHoleDirection(tile);
                if (input.x * outward.x + input.y * outward.y < 0
                    && (head.pos - room.MiddleOfTile(tile)).sqrMagnitude <= 100f)
                {
                    gripping = false;
                    lizard.enteringShortCut = tile;
                    return;
                }
            }

            if (regrabDelay > 0)
                regrabDelay--;
            if (jumpPressed && gripping)
            {
                gripping = false;
                regrabDelay = RegrabDelay;
                foreach (BodyChunk chunk in lizard.bodyChunks)
                    chunk.vel += new Vector2(input.x * 4f, 6f);
                return;
            }
            if (jumpPressed && System.Array.Exists(lizard.bodyChunks, chunk => chunk.ContactPoint.y < 0))
            {
                foreach (BodyChunk chunk in lizard.bodyChunks)
                    chunk.vel.y = Mathf.Max(chunk.vel.y, 6f);
                return;
            }

            if (regrabDelay > 0 || (!gripping && input.y <= 0) || input.jmp)
            {
                gripping = false;
                return;
            }

            // Room beams include the temporary crossbar created by a spear stuck in a wall.
            bool onBeam = room.GetTile(tile).AnyBeam;
            bool onWall = HasSideGrip(room, head);
            if (!onBeam && !onWall)
            {
                gripping = false;
                return;
            }

            gripping = true;
            float climb = input.y * GripSpeed;
            float sideways = input.x * GripSpeed;
            foreach (BodyChunk chunk in lizard.bodyChunks)
            {
                chunk.vel.y = Mathf.Lerp(chunk.vel.y, climb, .75f);
                chunk.vel.x = Mathf.Lerp(chunk.vel.x, sideways, .65f);
            }
        }

        private static bool HasSideGrip(Room room, BodyChunk chunk)
        {
            float reach = chunk.rad + 3f;
            return room.GetTile(chunk.pos + Vector2.left * reach).Solid
                || room.GetTile(chunk.pos + Vector2.right * reach).Solid;
        }
    }
}
