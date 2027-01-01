// Explicit dependency doubles for a component test, not a Unity/game simulation.
using System.Reflection;
public class UnityObject { public static implicit operator bool(UnityObject value) => value != null; }
public class Vessel : UnityObject {
    public Guid id; public bool loaded = true; public ProtoVessel protoVessel = new();
    public int Activations, Loads;
    public void Load() { Loads++; loaded = true; }
    public void MakeActive() { Activations++; }
}
public static class FlightGlobals {
    public static Vessel ActiveVessel;
    public static Dictionary<Guid,Vessel> Vessels = new();
    public static int Finds, Forced;
    public static Vessel FindVessel(Guid id) { Finds++; return Vessels.GetValueOrDefault(id); }
    public static void ForceSetActiveVessel(Vessel vessel) { Forced++; ActiveVessel = vessel; }
}
public static class FlightInputHandler { public static int Neutral; public static void SetNeutralControls() { Neutral++; } }
public class ProtoVessel { public Dictionary<uint,ProtoPart> Parts = new(); }
public class ProtoPart { public Part partRef; }
public class Part : UnityObject {
    public int Couples; public Part CoupledTo; public bool IgnoreDuringCouple;
    public T FindModuleImplementing<T>() where T : class => null;
    public void Couple(Part other) {
        Couples++; CoupledTo = other;
        IgnoreDuringCouple = LmpClient.Systems.VesselCoupleSys.VesselCoupleSystem.Singleton.IgnoreEvents;
    }
}
public class ModuleDockingNode : UnityObject { public void DockToVessel(ModuleDockingNode other) { throw new NotSupportedException("Not simulated"); } }
public class ModuleGrappleNode : UnityObject { private void Grapple(ProtoPart a, ProtoPart b) { throw new NotSupportedException("Not simulated"); } }
public class KerbalSeat : UnityObject { }
public class KerbalEVA : UnityObject { public KerbalSeat kerbalSeat; public Fsm fsm; public object On_seatBoard; }
public class Fsm { public void RunEvent(object e) { throw new NotSupportedException("Not simulated"); } }
namespace HarmonyLib { public static class AccessTools { public const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static; } }
namespace LmpClient.Extensions { public static class ProtoExtensions { public static ProtoPart GetProtoPart(this ProtoVessel vessel, uint id) => vessel.Parts.GetValueOrDefault(id); } }
namespace LmpCommon.Enums { public enum CoupleTrigger { DockingNode, GrappleNode, Kerbal, Other } }
namespace LmpCommon.Message.Data.Vessel { public class VesselCoupleMsgData { public Guid VesselId, CoupledVesselId; public uint PartFlightId, CoupledPartFlightId; public int Trigger; } }
namespace LmpClient.VesselUtilities {
    public static class VesselCommon {
        public static bool Allow; public static int Checks;
        public static bool DoVesselChecks(Guid id) { Checks++; return Allow; }
    }
}
namespace LmpClient.Systems.VesselRemoveSys {
    public class VesselRemoveSystem {
        public static VesselRemoveSystem Singleton = new();
        public List<Guid> Kills = new();
        public void KillVessel(Guid id, bool server, string reason) { Kills.Add(id); }
    }
}
namespace LmpClient.Systems.VesselCoupleSys { public class VesselCoupleSystem { public static VesselCoupleSystem Singleton = new(); public bool IgnoreEvents; } }
