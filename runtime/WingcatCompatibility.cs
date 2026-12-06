using System;
using System.Collections.Generic;
using System.Reflection;
using System.Reflection.Emit;
using BepInEx.Logging;
using HarmonyLib;

namespace SlugcatCreator
{
    internal static class WingcatCompatibility
    {
        internal static void Register(Harmony harmony, ManualLogSource log)
        {
            Type plugin = AccessTools.TypeByName("MMWingCat.Plugin");
            if (plugin == null)
                return;

            try
            {
                MethodInfo update = AccessTools.Method(plugin, "Player_Update");
                if (update != null)
                    harmony.Patch(update, transpiler: new HarmonyMethod(
                        typeof(WingcatCompatibility), "GuardRoomAfterUpdate"));
            }
            catch (Exception error)
            {
                log.LogWarning(error);
            }
        }

        private static IEnumerable<CodeInstruction> GuardRoomAfterUpdate(
            IEnumerable<CodeInstruction> instructions, ILGenerator generator, MethodBase original)
        {
            var code = new List<CodeInstruction>(instructions);
            ParameterInfo[] parameters = original.GetParameters();
            if (parameters.Length != 3 || parameters[1].ParameterType != typeof(Player))
                return code;

            int call = code.FindIndex(instruction => instruction.opcode == OpCodes.Callvirt
                && instruction.operand is MethodInfo
                && ((MethodInfo)instruction.operand).Name == "Invoke"
                && ((MethodInfo)instruction.operand).DeclaringType == parameters[0].ParameterType);
            if (call < 0 || call + 1 >= code.Count)
                return code;

            // Wingcat 1.0.0 reads room after the original update, which can move the player into a shortcut.
            Label hasRoom = generator.DefineLabel();
            code[call + 1].labels.Add(hasRoom);
            code.InsertRange(call + 1, new[] {
                new CodeInstruction(original.IsStatic ? OpCodes.Ldarg_1 : OpCodes.Ldarg_2),
                new CodeInstruction(OpCodes.Ldfld, AccessTools.Field(typeof(UpdatableAndDeletable), "room")),
                new CodeInstruction(OpCodes.Brtrue, hasRoom),
                new CodeInstruction(OpCodes.Ret),
            });
            return code;
        }
    }
}
