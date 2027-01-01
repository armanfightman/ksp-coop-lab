using System.Reflection;
using System.Text.Json;
using LmpClient.Systems.VesselCoupleSys;
using LmpClient.Systems.VesselRemoveSys;
using LmpClient.VesselUtilities;
using LmpCommon.Enums;
using LmpCommon.Message.Data.Vessel;

static class Program {
    static readonly Guid StrongId = Guid.Parse("11111111-1111-1111-1111-111111111111");
    static readonly Guid WeakId = Guid.Parse("22222222-2222-2222-2222-222222222222");
    static readonly FieldInfo[] Fields = typeof(VesselCouple).GetFields(BindingFlags.Static | BindingFlags.NonPublic).Where(f => !f.IsInitOnly).ToArray();
    static void Check(bool condition, string message) { if (!condition) throw new Exception(message); }
    static void Reset() {
        foreach(var f in Fields) f.SetValue(null, f.FieldType == typeof(bool) ? false : null);
        FlightGlobals.ActiveVessel = null; FlightGlobals.Vessels.Clear(); FlightGlobals.Finds = 0; FlightGlobals.Forced = 0;
        FlightInputHandler.Neutral = 0; VesselCommon.Allow = true; VesselCommon.Checks = 0;
        VesselRemoveSystem.Singleton.Kills.Clear(); VesselCoupleSystem.Singleton.IgnoreEvents = false;
    }
    static Vessel Ship(Guid id, uint part) {
        var vessel = new Vessel { id = id };
        vessel.protoVessel.Parts[part] = new ProtoPart { partRef = new Part() };
        FlightGlobals.Vessels.Add(id, vessel); return vessel;
    }
    static bool Run(bool immediate) {
        if(immediate) return VesselCouple.ProcessCouple(new VesselCoupleMsgData {
            VesselId=StrongId, CoupledVesselId=WeakId, PartFlightId=1, CoupledPartFlightId=2, Trigger=(int)CoupleTrigger.Other });
        return new VesselCouple { VesselId=StrongId, CoupledVesselId=WeakId, PartFlightId=1, CoupledPartFlightId=2, Trigger=CoupleTrigger.Other }.ProcessCouple();
    }
    static void Set(string name, object value) => Fields.Single(f=>f.Name==name).SetValue(null,value);
    static void Scenario(string name, bool immediate) {
        Reset(); var strong=Ship(StrongId,1); var weak=Ship(WeakId,2); FlightGlobals.ActiveVessel=strong;
        if(name.StartsWith("rejected")) {
            VesselCommon.Allow=false;
            var stale = new Vessel { id=Guid.Parse("33333333-3333-3333-3333-333333333333") };
            if(name!="rejected-null-cache") { Set("_dominantVessel",stale); Set("_weakVessel",weak); Set("_activeVesselIsWeakVessel",true); }
            if(name=="rejected-active-weak") FlightGlobals.ActiveVessel=weak;
            var before=Fields.Select(f=>f.GetValue(null)).ToArray();
            Check(!Run(immediate),"rejected result must be false");
            Check(FlightGlobals.Finds==0,"rejected update performed vessel lookup");
            Check(VesselRemoveSystem.Singleton.Kills.Count==0,"rejected update killed weak vessel");
            Check(stale.Activations==0 && strong.Activations==0 && FlightGlobals.Forced==0 && FlightInputHandler.Neutral==0,"rejected update activated a cached vessel");
            Check(Fields.Select((f,i)=>Equals(f.GetValue(null),before[i])).All(x=>x),"rejected update mutated static state");
        } else if(name.StartsWith("missing")) {
            if(name=="missing-dominant") FlightGlobals.Vessels.Remove(StrongId);
            if(name=="missing-weak") FlightGlobals.Vessels.Remove(WeakId);
            if(name=="missing-part") weak.protoVessel.Parts.Clear();
            Check(!Run(immediate),"failed coupling must return false");
            Check(VesselRemoveSystem.Singleton.Kills.SequenceEqual(new[]{WeakId}),"permitted failure must retain weak cleanup");
            Check(strong.Activations==0 && FlightGlobals.Forced==0 && FlightInputHandler.Neutral==0,"failed coupling ran post-success activation");
        } else {
            if(name=="success-active-weak") FlightGlobals.ActiveVessel=weak;
            if(name=="success-no-active") FlightGlobals.ActiveVessel=null;
            strong.loaded=false; weak.loaded=false;
            Check(Run(immediate),"permitted coupling must succeed");
            var part=weak.protoVessel.Parts[2].partRef;
            Check(part.Couples==1 && ReferenceEquals(part.CoupledTo,strong.protoVessel.Parts[1].partRef),"weak must couple to dominant exactly once");
            Check(part.IgnoreDuringCouple && !VesselCoupleSystem.Singleton.IgnoreEvents,"native replay event guard changed");
            Check(VesselRemoveSystem.Singleton.Kills.Count==0,"success killed weak vessel");
            Check(strong.Activations==(name=="success-active-dominant"?1:0),"wrong dominant activation");
            Check(FlightGlobals.Forced==(name=="success-active-weak"?1:0),"wrong forced activation");
            Check(FlightInputHandler.Neutral==(name=="success-no-active"?0:1),"wrong neutral-controls count");
            Check(strong.Loads==(name=="success-no-active"?0:1) && weak.Loads==strong.Loads,"force-load semantics changed");
        }
        Check(VesselCommon.Checks==1,"admission policy must run exactly once");
    }
    public static int Main() {
        var cases=new[]{"rejected-null-cache","rejected-stale-cache","rejected-active-weak","missing-dominant","missing-weak","missing-part","success-active-dominant","success-active-weak","success-no-active"};
        var results=new List<object>(); int passed=0,failed=0;
        foreach(var immediate in new[]{true,false}) foreach(var name in cases) {
            try { Scenario(name,immediate); passed++; results.Add(new{name,entrypoint=immediate?"immediate":"queued",status="PASS"}); }
            catch(Exception ex) { failed++; results.Add(new{name,entrypoint=immediate?"immediate":"queued",status="FAIL",error=ex.GetType().Name+": "+ex.Message}); }
        }
        Console.WriteLine(JsonSerializer.Serialize(new{kind="component-with-explicit-dependency-doubles",gameplay="NOT RUN",total=passed+failed,passed,failed,results},new JsonSerializerOptions{WriteIndented=true}));
        return failed==0?0:1;
    }
}
