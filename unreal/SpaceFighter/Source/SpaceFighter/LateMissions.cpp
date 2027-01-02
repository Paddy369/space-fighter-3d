// Missions 13-18, with the parts that SafePassage.cpp and FirstContact.cpp share. Each one is a short script built from the same parts: goals shown on the
// HUD, timed events, warp-in groups for both sides, capture beacons and a veteran reserve.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "Algo/Count.h"
#include "BattleAudio.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "ShipCatalog.h"
#include "SpaceEffectActor.h"
#include "SpaceEnvironment.h"

namespace
{
    constexpr EShipFaction Ours = EShipFaction::Katuri;
    constexpr EShipFaction Theirs = EShipFaction::Terran;
    constexpr double BeaconRadius = 13000.;
    constexpr float BeaconSeconds = 7.f;
    constexpr float RepairSeconds = 7.f;

    const FVector Cripples[] = {{12000, -46000, 0}, {34000, 4000, 0}, {6000, 50000, 0}};
    const FVector BeaconSites[] = {{-12000, -40000, 0}, {8000, 42000, 0}, {50000, -2000, 0}};
    const FVector SovereignStops[] = {{26000, 8000, 0}, {-8000, 64000, 0}, {58000, -42000, 0}};
    const FVector Lantern(-12000, 0, 0);
    const FVector Crown(46000, 0, 0);
    const FVector Pylons[] = {{10000, -40000, 0}, {10000, 40000, 0}, {70000, -34000, 0}};

    struct FShot { const TCHAR* Title; const TCHAR* Body; FVector Focus; float Height; };
    struct FBriefing { FVector Base; const TCHAR* Arrival; FShot Shots[3]; };
    const FBriefing Briefings[] = {
        {{-52000, 0, 0}, TEXT("Kuiper Graveyard  ·  Three distress calls among the wrecks"), {
            {TEXT("DISTRESS CALLS"), TEXT("Three of our warships lie dead in space with their drives burned out."), {20000, 4000, 0}, 92000},
            {TEXT("HUNTERS ON THE SCENT"), TEXT("Terran packs are already circling each of them."), {12000, -46000, 0}, 46000},
            {TEXT("NO ONE LEFT BEHIND"), TEXT("Clear the space around a stranded ship and its crew will restart the drives."), {-46000, 0, 0}, 56000}}},
        {{-58000, 0, 0}, TEXT("Orion Gates  ·  Three warp beacons, one network"), {
            {TEXT("THE ORION NETWORK"), TEXT("While the Terrans hold these beacons, they can call patrols from anywhere."), {14000, 0, 0}, 98000},
            {TEXT("TURN THEIR OWN GATES"), TEXT("Fly inside a beacon ring and hold it. Each one you take brings our ships through instead."), {-12000, -40000, 0}, 46000},
            {TEXT("THREE KEYS"), TEXT("Choose your order. Every beacon still in Terran hands keeps calling for help."), {-52000, 0, 0}, 56000}}},
        {{-54000, -10000, 0}, TEXT("Vega Shallows  ·  The Terran flagship has been sighted"), {
            {TEXT("TFS SOVEREIGN"), TEXT("The admiral who burned Sirius Prime commands from this ship."), {26000, 8000, 0}, 44000},
            {TEXT("SHIELD TENDERS"), TEXT("Petrel tenders feed its shield. Kill them first or your fire is wasted."), {26000, 8000, 0}, 62000},
            {TEXT("THE HUNT"), TEXT("It will run when it is hurt. Follow it, and do not let it escape."), {-48000, -10000, 0}, 56000}}},
        {{-30000, 0, 0}, TEXT("Tarymar Deep  ·  The last lit station on the frontier"), {
            {TEXT("LANTERN STATION"), TEXT("Twelve thousand refugees are aboard. The relief fleet is two minutes away."), {-12000, 0, 0}, 50000},
            {TEXT("ATTACK FROM EVERY SIDE"), TEXT("Watch for breacher tugs. Each one that docks tears the station open."), {14000, 0, 0}, 96000},
            {TEXT("KEEP THE LIGHT ON"), TEXT("Hold until the relief fleet arrives, then strike back together."), {-20000, 0, 0}, 56000}}},
        {{-52000, 0, 0}, TEXT("Pale Gate  ·  Captain Voss is asking for safe passage"), {
            {TEXT("TFS MERIDIAN"), TEXT("Voss's carrier and four thousand people want to leave the war."), {-16000, 0, 0}, 46000},
            {TEXT("SCATTERED SHIPS"), TEXT("Three of her escorts are cut off. Fly close to each one to hand over our codes."), {8000, 0, 0}, 98000},
            {TEXT("THE PALE GATE"), TEXT("Then bring the Meridian to the gate. Kane's loyalists will try to hold it shut."), {56000, 0, 0}, 56000}}},
        {{-64000, 0, 0}, TEXT("The Crown  ·  Last shipyard of the Terran Empire"), {
            {TEXT("THE CROWN"), TEXT("Three pylons shield the last Terran fortress. Nothing gets through while they stand."), {46000, 0, 0}, 70000},
            {TEXT("BREAK THE PYLONS"), TEXT("Every pylon that falls weakens the shield and opens the way for our second fleet."), {10000, -40000, 0}, 50000},
            {TEXT("ONE LAST BATTLE"), TEXT("Everyone who came back from the long war is here. Finish it."), {-56000, 0, 0}, 62000}}},
        {{-46000, 0, 0}, TEXT("Sirius Prime  ·  Eleven weeks after the war"), {
            {TEXT("HOME"), TEXT("The first transports were on their way back when the sky began to grow."), {-20000, 0, 0}, 62000},
            {TEXT("THE SYRRITH CONCLAVE"), TEXT("They do not build ships, they grow them. Every seed that lands makes this world theirs."), {34000, 0, 0}, 88000},
            {TEXT("THE GARDEN"), TEXT("Nine seed ships, three sowings. Do not let them come down."), {-36000, 0, 0}, 56000}}},
        {{-56000, 0, 0}, TEXT("The Hollow  ·  Two fleets, neither of them ours"), {
            {TEXT("THE OZUUN SYNOD"), TEXT("Stones that were here before our stars had names. The Syrrith have woken them."), {26000, 40000, 0}, 56000},
            {TEXT("AN OLDER WAR"), TEXT("They have fought each other for longer than we have been able to write."), {24000, 0, 0}, 104000},
            {TEXT("THE HOLLOW"), TEXT("Both flagships are here. So are we, and so is Captain Voss."), {-46000, 4000, 0}, 56000}}},
        {{-62000, 0, 0}, TEXT("The Still Point  ·  Everyone is here"), {
            {TEXT("THE FIRST TREE"), TEXT("Every Syrrith ship grew from it. While it lives they cannot leave."), {34000, -44000, 0}, 60000},
            {TEXT("THE LAST STONE"), TEXT("The Ozuun made one promise, to outlast the Tree. They will not leave either."), {38000, 46000, 0}, 60000},
            {TEXT("FOUR FLEETS"), TEXT("Each station has a guardian. Break one side, and the other has no reason to stay."), {-50000, 0, 0}, 62000}}},
        {{-20000, 0, 0}, TEXT("Battle simulation  ·  No end condition"), {
            {TEXT("THE LONG NIGHT"), TEXT("A simulation of the night Sirius Prime fell. Nobody has ever won it."), {-10000, 0, 0}, 62000},
            {TEXT("WAVE AFTER WAVE"), TEXT("Every wave is larger than the last. Your ship gains a refit every second wave."), {20000, 0, 0}, 92000},
            {TEXT("HOW LONG CAN YOU HOLD?"), TEXT("Friendly wings join every third wave. Your five best runs are kept."), {-14000, 0, 0}, 50000}}},
        {{-30000, 0, 0}, TEXT("Battle simulation  ·  Training range above Sirius Prime"), {
            {TEXT("FLIGHT SCHOOL"), TEXT("One control at a time, then a small mock fight. Nothing here can hurt you for long."), {-16000, 0, 0}, 40000}}},
        {{-34000, 0, 0}, TEXT("Battle simulation  ·  Your own rules"), {
            {TEXT("CUSTOM BATTLE"), TEXT("The simulated fleets are taking position."), {0, 0, 0}, 88000}}},
    };

    const FBriefing& BriefingFor(int32 Mission)
    {
        return Briefings[FMath::Clamp(Mission - 13, 0, int32(UE_ARRAY_COUNT(Briefings)) - 1)];
    }
}

FVector AMissionOneDirector::GetLateMissionBase(int32 Mission) { return BriefingFor(Mission).Base; }
const TCHAR* AMissionOneDirector::GetLateMissionArrival(int32 Mission) { return BriefingFor(Mission).Arrival; }

void AMissionOneDirector::ResetScript()
{
    Goals.Reset();
    Beacons.Reset();
    Timeline.Reset();
    Reserve.Reset();
    Marks.Reset();
    Act = 0;
    ActTime = 0.f;
    ReserveDelay = 0.f;
    RaidCount = 0;
    RaidTimer = 0.f;
    if (TActorIterator<ASpaceEnvironment> Env(GetWorld()); Env)
        for (int32 I = 0; I < ASpaceEnvironment::BeaconCount; ++I) Env->SetBeacon(I, false, FVector::ZeroVector, 0.f, FLinearColor::White);
}

FMissionGoal& AMissionOneDirector::AddGoal(FName Id, const FString& Text, bool bBonus, int32 Needed, float Seconds)
{
    FMissionGoal& Goal = Goals.AddDefaulted_GetRef();
    Goal.Id = Id;
    Goal.Text = Text;
    Goal.bBonus = bBonus;
    Goal.Needed = Needed;
    Goal.TimeLeft = Seconds;
    return Goal;
}

FMissionGoal* AMissionOneDirector::FindGoal(FName Id)
{
    return Goals.FindByPredicate([Id](const FMissionGoal& Goal){ return Goal.Id == Id; });
}

void AMissionOneDirector::ResolveGoal(FName Id, bool bDone)
{
    FMissionGoal* Goal = FindGoal(Id);
    if (!Goal || Goal->State != EGoalState::Active) return;
    Goal->State = bDone ? EGoalState::Done : EGoalState::Failed;
    Goal->TimeLeft = Goal->Progress = -1.f;
    Goal->bMark = false;
    if (bDone)
    {
        if (Goal->Needed) Goal->Count = Goal->Needed;
        Score += Goal->bBonus ? 2500 : 1500;
    }
    StationAlert = (bDone ? TEXT("COMPLETE  /  ") : TEXT("FAILED  /  ")) + Goal->Text.ToUpper();
    StationAlertUntil = GetWorld()->GetTimeSeconds() + 3.5f;
    if (!bSelfReviewMode) UBattleAudio::PlayLocal(GetWorld(), bDone ? TEXT("Recharge") : TEXT("LowHullWarn"), .4f);
    UE_LOG(LogTemp, Display, TEXT("Mission goal %s %s at %.0fs"), *Id.ToString(), bDone ? TEXT("done") : TEXT("failed"), MissionElapsedSec);
}

void AMissionOneDirector::Announce(const FString& Title, const FString& Body, const FString& Objective)
{
    CaptionTitle = CombatTitle = Title;
    CaptionBody = CombatBody = Body;
    if (!Objective.IsEmpty()) ObjectiveText = Objective;
    if (MissionElapsedSec > 0.f && !bSelfReviewMode) UBattleAudio::PlayLocal(GetWorld(), TEXT("WaveAlert"), .19f, .65f);
}

void AMissionOneDirector::After(float Seconds, TFunction<void()> Event)
{
    Timeline.Add({MissionElapsedSec + Seconds, MoveTemp(Event)});
}

// A wedge of ships facing a point, four abreast, in the order given.
TArray<AAIShip*> AMissionOneDirector::WarpGroup(EShipFaction Side, const TArray<const TCHAR*>& Keys,
                                                const FVector& Centre, const FVector& Toward)
{
    TArray<AAIShip*> Group;
    const FRotator Facing(0.f, (Toward - Centre).Rotation().Yaw, 0.f);
    TArray<const TCHAR*> Roster(Keys);
    if (Factions::IsFoe(Side))
    {
        // The enemy answers a large veteran fleet with larger groups. Carriers stay single.
        const int32 Extra = FMath::RoundToInt(Roster.Num() * .9f * FMath::Min(1.f, ReturningHulls.Num()/32.f));
        for (int32 N = 0, From = 0; N < Extra; ++From)
        {
            const TCHAR* Key = Roster[From % Keys.Num()];
            if (const FShipSpec* Hull = FShipCatalog::Find(Key); Hull && (Hull->Role == EAITacticalRole::Carrier || (Side != Theirs && Hull->Role == EAITacticalRole::CapitalLine)))
            {
                if (From > 2*Keys.Num() && !N) break;
                continue;
            }
            Roster.Add(Key);
            ++N;
        }
    }
    const int32 Total = Roster.Num();
    int32 I = 0;
    for (const TCHAR* Key : Roster)
    {
        const int32 Row = I/4, Abreast = FMath::Min(4, Total - Row*4);
        const double Lane = I % 4 - (Abreast-1)*.5;
        const FVector Offset(-Row*7000. - FMath::Abs(Lane)*1500., Lane*6800., 0.);
        AAIShip* Ship = SpawnFleetShip(Key, Side, Centre + Facing.RotateVector(Offset), Facing, false, Side == Ours);
        if (Ship)
        {
            Ship->Behavior = EAIBehavior::Combat;
            Group.Add(Ship);
        }
        ++I;
    }
    if (Side == Ours && MissionElapsedSec > 0.f) InitialAllies += Group.Num();
    return Group;
}

int32 AMissionOneDirector::CallReserve(int32 Number, const FVector& Where, const FVector& Toward)
{
    const int32 Called = FMath::Min(Number, Reserve.Num());
    for (int32 I = 0; I < Called; ++I)
    {
        const FVector Slot = Where + FVector(-(I/4)*6500., (I%4 - 1.5)*6800., 0.);
        if (AAIShip* Ship = SpawnFleetShip(Reserve[I], Ours, Slot, FRotator(0.f, (Toward-Slot).Rotation().Yaw, 0.f), false, true))
        {
            Ship->Behavior = EAIBehavior::Combat;
            ++InitialAllies;
        }
    }
    Reserve.RemoveAt(0, Called);
    return Called;
}

int32 AMissionOneDirector::CountFleet() const
{
    int32 Count = 0;
    for (const auto& Ship : AlliedShips)
        Count += Ship.IsValid() && !Ship->bDestroyed && !Ship->bEscaped && !Ship->bIsCarrierCraft && !Ship->IsStationary();
    return Count;
}

AAIShip* AMissionOneDirector::SpawnStranded(const TCHAR* Key, const TCHAR* Name, const FVector& Where)
{
    AAIShip* Ship = SpawnFleetShip(Key, Ours, Where, FRotator(0.f, 150.f, 0.f), false, true, Name);
    if (!Ship) return nullptr;
    Ship->Behavior = EAIBehavior::StationaryOutpost; // Guns only, until the drives restart.
    Ship->SetActorLocation(FVector(Where.X, Where.Y, 0.));
    Ship->MaxHull *= 1.3f + 2.2f*FMath::Min(1.f, ReturningHulls.Num()/32.f); // Outlast the larger packs until help arrives.
    Ship->CurrentHull = Ship->MaxHull*.6f;
    Ship->CurrentShield = Ship->MaxShield*.5f;
    Ship->IncomingDamageMultiplier = .45f;
    ObjectiveStations.Add(Ship);
    Marks.Add(Ship);
    FMissionGoal& Goal = AddGoal(Ship->ShipKey, FString(TEXT("Rescue ")) + Name, false);
    Goal.Ship = Ship;
    Goal.bMark = true;
    return Ship;
}

// The Sovereign's shield tenders circle it and make it nearly invulnerable.
void AMissionOneDirector::SpawnTenders(const FVector& Where)
{
    for (const double Side : {-7000., 7000.})
        if (AAIShip* Tender = SpawnFleetShip(TEXT("petrel"), Theirs, Where + FVector(0, Side, 0), FRotator(0, 180, 0), false, false, TEXT("Shield Tender")))
        {
            Tender->Behavior = EAIBehavior::Patrol;
            Tender->PatrolRadius = 7500.f;
            Tender->HomeLocation = Where;
            Tender->PatrolAngle = Side > 0 ? 0.f : PI;
            Tender->SetDurability(130.f, 90.f);
            Marks.Add(Tender);
        }
    if (FMissionGoal* Goal = FindGoal("tenders")) Goal->Needed += 2;
}

// Unarmed tugs on a run to a station. OnTransportDocked decides what happens if one arrives.
void AMissionOneDirector::SpawnTugs(int32 Number, const TCHAR* Name, const FVector& From, const FVector& Station)
{
    const FVector Away = (From - Station).GetSafeNormal2D();
    const FVector Across(-Away.Y, Away.X, 0);
    for (int32 I = 0; I < Number; ++I)
    {
        const FVector Start = From + Across*((I - (Number-1)*.5)*7000.);
        if (AAIShip* Tug = SpawnFleetShip(TEXT("atlas"), Theirs, Start, (-Away).Rotation(), false, false, Name))
        {
            Tug->Behavior = EAIBehavior::TransportRun;
            Tug->JumpPointLocation = Station + Away*14500. + Across*((I - (Number-1)*.5)*3000.);
            ++TransportsTotal;
        }
    }
    if (FMissionGoal* Goal = FindGoal("tugs"))
    {
        Goal->Needed += Number;
        Goal->Where = From;
    }
}

void AMissionOneDirector::OnTransportDocked(AAIShip* Tug)
{
    AAIShip* Station = BossOutpost.Get();
    if (!Station || Station->bDestroyed || !Station->IsStationary()) return;
    if (CurrentMission == 16)
    {
        ASpaceEffectActor::SpawnExplosion(GetWorld(), Tug->GetActorLocation(), 4.2f);
        UGameplayStatics::ApplyDamage(Station, 420.f, nullptr, Tug, UDamageType::StaticClass());
        StationAlert = TEXT("LANTERN STATION  /  HULL BREACHED BY A TUG");
    }
    else
    {
        Station->CurrentHull = FMath::Min(Station->MaxHull, Station->CurrentHull + Station->MaxHull*.12f);
        Station->CurrentShield = FMath::Min(Station->MaxShield, Station->CurrentShield + Station->MaxShield*.25f);
        ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Station->GetActorLocation(), FShipCatalog::FactionAccent(Theirs), 6.f);
        StationAlert = TEXT("CROWN FORTRESS  /  REPAIRED BY A REACTOR TUG");
    }
    StationAlertUntil = GetWorld()->GetTimeSeconds() + 3.5f;
}

void AMissionOneDirector::SetupLateMission(bool bStartCombatPhase)
{
    ResetScript();
    TransportsTotal = TransportsDestroyed = TransportsEscaped = 0;
    const FVector Base = BaseLocation;
    FVector PilotStart = Base + FVector(14000, 0, 0);
    FVector PilotGoal = Base + FVector(40000, 0, 0);

    if (CurrentMission == 13)
    {
        StationGroupLabel = TEXT("STRANDED SHIPS");
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("talon"), TEXT("scarab"), TEXT("scarab")}, Base + FVector(6000, 0, 0), FVector::ZeroVector);
        SpawnStranded(TEXT("manta"), TEXT("KFS Tidebreaker"), Cripples[0]);
        SpawnStranded(TEXT("nautilus"), TEXT("KFS Long Tooth"), Cripples[1]);
        SpawnStranded(TEXT("calyx"), TEXT("KFS Deep Bloom"), Cripples[2]);
        WarpGroup(Theirs, {TEXT("corsair"), TEXT("hornet"), TEXT("kestrel"), TEXT("kestrel")}, Cripples[0] + FVector(9000, -24000, 0), Cripples[0]);
        WarpGroup(Theirs, {TEXT("lancer"), TEXT("hornet"), TEXT("hornet"), TEXT("dart")}, Cripples[1] + FVector(27000, 0, 0), Cripples[1]);
        WarpGroup(Theirs, {TEXT("anvil"), TEXT("corsair"), TEXT("dart"), TEXT("dart")}, Cripples[2] + FVector(9000, 24000, 0), Cripples[2]);
        RaidTimer = 28.f;
        Announce(TEXT("NO ONE LEFT BEHIND"), TEXT("Drive the hunters off. A stranded ship restarts its drives once the space around it is clear."),
                 TEXT("Rescue the stranded warships · Save at least one"));
    }
    else if (CurrentMission == 14)
    {
        WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("scarab"), TEXT("scarab")}, Base + FVector(7000, 0, 0), FVector::ZeroVector);
        const TCHAR* Names[] = {TEXT("ALPHA"), TEXT("BETA"), TEXT("GAMMA")};
        for (int32 I = 0; I < 3; ++I)
        {
            FWarpBeacon& Beacon = Beacons.AddDefaulted_GetRef();
            Beacon.Name = Names[I];
            Beacon.Where = BeaconSites[I];
            FMissionGoal& Goal = AddGoal(Names[I], FString(TEXT("Capture beacon ")) + Names[I], false);
            Goal.Where = Beacon.Where;
            Goal.bMark = true;
        }
        AddGoal("speed", TEXT("Take all three quickly"), true, 0, 110.f);
        auto Garrison = [this, Base](std::initializer_list<const TCHAR*> Keys, const FVector& Site)
        {
            for (AAIShip* Ship : WarpGroup(Theirs, Keys, Site + (Base-Site).GetSafeNormal2D()*5000, Base))
            {
                Ship->Behavior = EAIBehavior::Patrol;
                Ship->HomeLocation = Site;
                Ship->PatrolRadius = 9000.f;
            }
        };
        Garrison({TEXT("corsair"), TEXT("halberd"), TEXT("hornet"), TEXT("kestrel"), TEXT("kestrel")}, BeaconSites[0]);
        Garrison({TEXT("corsair"), TEXT("lancer"), TEXT("anvil"), TEXT("dart"), TEXT("dart")}, BeaconSites[1]);
        Garrison({TEXT("bastion"), TEXT("lancer"), TEXT("bulwark"), TEXT("bulwark"), TEXT("twinboom"), TEXT("hornet"), TEXT("hornet")}, BeaconSites[2]);
        RaidTimer = 30.f;
        Announce(TEXT("THREE KEYS"), TEXT("Clear a beacon, then stay inside its ring. Our reinforcements come through the ones you hold."),
                 TEXT("Capture all three warp beacons, then hold the network"));
    }
    else if (CurrentMission == 15)
    {
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("manta"), TEXT("sickle"), TEXT("talon"), TEXT("talon"), TEXT("scarab"), TEXT("scarab")}, Base + FVector(7000, 0, 0), SovereignStops[0]);
        AAIShip* Flagship = SpawnFleetShip(TEXT("bastion"), Theirs, SovereignStops[0], FRotator(0, 195, 0), false, false, TEXT("TFS Sovereign"));
        if (Flagship)
        {
            Flagship->SetDurability(2400.f, 900.f);
            Flagship->bIsBossOutpost = true;
            BossOutpost = Flagship;
        }
        FMissionGoal& Goal = AddGoal("sovereign", TEXT("Destroy the TFS Sovereign"), false);
        Goal.Ship = Flagship;
        Goal.bMark = true;
        AddGoal("tenders", TEXT("Cut its shield tenders"), true);
        SpawnTenders(SovereignStops[0]);
        WarpGroup(Theirs, {TEXT("halberd"), TEXT("halberd"), TEXT("corsair"), TEXT("corsair"), TEXT("kestrel"), TEXT("kestrel"), TEXT("hornet")}, SovereignStops[0] + FVector(-9000, 0, 0), Base);
        PilotGoal = SovereignStops[0];
        Announce(TEXT("HUNT THE SOVEREIGN"), TEXT("Shield tenders protect the flagship. Destroy them, then hit it with everything."),
                 TEXT("Destroy the TFS Sovereign before it escapes"));
    }
    else if (CurrentMission == 16)
    {
        StationGroupLabel = TEXT("LANTERN STATION");
        if (AAIShip* Station = SpawnFleetShip(TEXT("starbase"), Ours, Lantern, FRotator::ZeroRotator, false, true, TEXT("Lantern Station")))
        {
            BossOutpost = Station;
            ObjectiveStations.Add(Station);
        }
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("manta"), TEXT("sickle")}, Lantern + FVector(21000, 0, 0), FVector(90000, 0, 0));
        WarpGroup(Ours, {TEXT("scarab"), TEXT("talon"), TEXT("scarab")}, Lantern + FVector(15000, 18000, 0), FVector(90000, 30000, 0));
        WarpGroup(Theirs, {TEXT("corsair"), TEXT("corsair"), TEXT("hornet"), TEXT("hornet"), TEXT("kestrel"), TEXT("kestrel"), TEXT("kestrel")}, FVector(50000, -22000, 0), Lantern);
        AddGoal("hold", TEXT("Relief fleet arrives"), false, 0, 120.f);
        AddGoal("tugs", TEXT("Stop the breacher tugs"), true);
        PilotStart = Lantern + FVector(28000, 0, 0);
        PilotGoal = PilotStart + FVector(20000, -10000, 0);

        After(16.f, [this]
        {
            SpawnTugs(3, TEXT("Breacher Tug"), FVector(16000, 66000, 0), Lantern);
            WarpGroup(Theirs, {TEXT("hornet"), TEXT("hornet"), TEXT("dart"), TEXT("dart")}, FVector(20000, 58000, 0), Lantern);
            Announce(TEXT("BREACHER TUGS  —  EAST"), TEXT("Three tugs are running for the station. Destroy them before they dock."));
            Story(TEXT("Tugs"));
        });
        After(40.f, [this]
        {
            WarpGroup(Theirs, {TEXT("lancer"), TEXT("halberd"), TEXT("lancer"), TEXT("twinboom")}, FVector(-32000, -66000, 0), Lantern);
            Announce(TEXT("SIEGE LINE  —  WEST"), TEXT("Lancers are setting up on the far side of the station."));
        });
        After(52.f, [this]
        {
            WarpGroup(Ours, {TEXT("mite"), TEXT("scarab"), TEXT("scarab"), TEXT("mite"), TEXT("sickle")}, Lantern + FVector(0, -20000, 0), FVector(-32000, -66000, 0));
            Announce(TEXT("STATION MILITIA LAUNCHED"), TEXT("Volunteers from Lantern Station are joining the line. Cover them."));
        });
        After(66.f, [this]
        {
            SpawnTugs(3, TEXT("Breacher Tug"), FVector(64000, 26000, 0), Lantern);
            WarpGroup(Theirs, {TEXT("bulwark"), TEXT("bulwark"), TEXT("corsair")}, FVector(56000, 22000, 0), Lantern);
            Announce(TEXT("SECOND BREACHER RUN  —  NORTH"), TEXT("Three more tugs, this time with rocket escorts."));
        });
        After(90.f, [this]
        {
            WarpGroup(Theirs, {TEXT("anvil"), TEXT("bastion"), TEXT("anvil"), TEXT("corsair"), TEXT("corsair")}, FVector(58000, -14000, 0), Lantern);
            Announce(TEXT("THEY ARE THROWING EVERYTHING AT US"), TEXT("A Bastion leads the last assault. The relief fleet is close."));
        });
        After(104.f, [this]
        {
            // Captain Voss refuses the order, and part of the attack leaves with her.
            Story(TEXT("Voss"), 0.f);
            WithdrawEscorts(4);
        });
        Announce(TEXT("LAST LIGHT"), TEXT("Attacks will come from every side. Keep the station alive until relief arrives."),
                 TEXT("Protect Lantern Station until the relief fleet arrives"));
    }
    else if (CurrentMission == MissionMenu::Endless) SetupEndless();
    else if (CurrentMission == MissionMenu::School) SetupSchool();
    else if (CurrentMission == MissionMenu::Custom) SetupBattle();
    else if (CurrentMission == SafePassage) SetupSafePassage();
    else if (CurrentMission > MissionMenu::Finale) SetupFirstContact();
    else // Mission 18
    {
        StationGroupLabel = TEXT("SHIELD PYLONS");
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("nautilus"), TEXT("sickle"), TEXT("manta"), TEXT("talon"), TEXT("talon"), TEXT("manta"),
                         TEXT("calyx"), TEXT("sickle"), TEXT("talon"), TEXT("chrysalis")}, Base + FVector(12000, 0, 0), Crown);
        if (AAIShip* Fort = SpawnFleetShip(TEXT("fortress"), Theirs, Crown, FRotator(0, 180, 0), false, false, TEXT("Crown Fortress")))
        {
            Fort->bIsBossOutpost = true;
            Fort->IncomingDamageMultiplier = .1f;
            BossOutpost = Fort;
        }
        AddGoal("pylons", TEXT("Break the shield pylons"), false, 3);
        FMissionGoal& Goal = AddGoal("crown", TEXT("Destroy the Crown Fortress"), false);
        Goal.Ship = BossOutpost;
        for (const FVector& Where : Pylons)
        {
            if (AAIShip* Pylon = SpawnFleetShip(TEXT("outpost"), Theirs, Where, FRotator(0, 180, 0), false, false, TEXT("Shield Pylon")))
            {
                Pylon->SetDurability(900.f, 600.f);
                ObjectiveStations.Add(Pylon);
                Marks.Add(Pylon);
            }
        }
        WarpGroup(Theirs, {TEXT("corsair"), TEXT("halberd"), TEXT("hornet"), TEXT("hornet")}, Pylons[0] + FVector(-14000, 0, 0), Base);
        WarpGroup(Theirs, {TEXT("corsair"), TEXT("halberd"), TEXT("hornet"), TEXT("hornet")}, Pylons[1] + FVector(-14000, 0, 0), Base);
        WarpGroup(Theirs, {TEXT("twinboom"), TEXT("bastion"), TEXT("bastion"), TEXT("twinboom"), TEXT("lancer"), TEXT("haven"), TEXT("lancer")}, Crown + FVector(-20000, 0, 0), Base);
        PilotStart = Base + FVector(20000, 0, 0);
        PilotGoal = Crown;
        Announce(TEXT("CROWN OF ASHES"), TEXT("The fortress cannot be hurt while its pylons stand. Pick a flank and break them."),
                 TEXT("Break three shield pylons, then destroy the Crown Fortress"));
    }

    if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
    {
        Player->ResetFlightState(FTransform(FRotator(0.f, (PilotGoal - PilotStart).Rotation().Yaw, 0.f), PilotStart));
        Player->HullMesh->SetVisibility(true, true);
    }
    if (bStartCombatPhase) Phase = EMissionPhase::CombatWave1;
    WaveTime = 0.f;
    TickBeacons(0.f); // Show the rings during the briefing.
}

void AMissionOneDirector::UpdateLateIntro(float Dt)
{
    constexpr float Hold = 4.6f;
    PhaseTime += Dt;
    if (!bFlagA)
    {
        bFlagA = true;
        ClearAllShips();
        SetupMissionCombat(CurrentMission, false);
    }
    const auto& Shots = BriefingFor(CurrentMission).Shots;
    const int32 Index = FMath::FloorToInt(PhaseTime/Hold);
    if (Index >= UE_ARRAY_COUNT(Shots) || !Shots[Index].Body) return FinishIntroIntoCombat();
    const FShot& Shot = Shots[Index];
    const FShot& Last = Shots[FMath::Max(0, Index-1)];
    const float Pan = Index ? FMath::SmoothStep(0.f, 1.9f, PhaseTime - Index*Hold) : 1.f;
    CaptionTitle = Index ? Shot.Title : MissionTitle;
    CaptionBody = Shot.Body;
    SetOverheadCamera(FMath::Lerp(Last.Focus, Shot.Focus, Pan),
        FMath::Lerp(Last.Height, Shot.Height, Pan) * (1.f - .03f*FMath::Min(1.f, (PhaseTime - Index*Hold)/Hold)));
}

// Rings fill while we outnumber the Terrans inside them. The pilot counts as three ships.
void AMissionOneDirector::TickBeacons(float Dt)
{
    TActorIterator<ASpaceEnvironment> Env(GetWorld());
    const AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    for (int32 I = 0; I < Beacons.Num(); ++I)
    {
        FWarpBeacon& Beacon = Beacons[I];
        auto Inside = [&Beacon](const TArray<TWeakObjectPtr<AAIShip>>& Ships)
        {
            int32 Count = 0;
            for (const auto& Ship : Ships)
                Count += Ship.IsValid() && !Ship->bDestroyed && !Ship->bArriving && FVector::Dist2D(Ship->GetActorLocation(), Beacon.Where) < BeaconRadius;
            return Count;
        };
        if (!Beacon.bOurs && Dt > 0.f)
        {
            const int32 Friends = Inside(AlliedShips) + (Player && !Player->bDestroyed && FVector::Dist2D(Player->GetActorLocation(), Beacon.Where) < BeaconRadius ? 3 : 0);
            const int32 Foes = Inside(HostileShips);
            Beacon.bContested = Friends > 0 && Foes > 0;
            if (Friends > Foes) Beacon.Hold += Dt/BeaconSeconds * (Foes ? .5f : 1.f);
            else if (Foes > Friends) Beacon.Hold -= Dt/(2.f*BeaconSeconds);
            Beacon.Hold = FMath::Clamp(Beacon.Hold, 0.f, 1.f);
            if (FMissionGoal* Goal = FindGoal(*Beacon.Name)) Goal->Progress = Beacon.Hold;
            if (Beacon.Hold >= 1.f)
            {
                Beacon.bOurs = true;
                OnBeaconTaken(I);
            }
        }
        if (Env)
            Env->SetBeacon(I, true, Beacon.Where, BeaconRadius, Beacon.bOurs ? FLinearColor(.10f,.95f,.72f) :
                FMath::Lerp(FLinearColor(1.f,.30f,.10f), FLinearColor(1.f,.86f,.24f), Beacon.Hold));
    }
}

void AMissionOneDirector::OnBeaconTaken(int32 Index)
{
    const FWarpBeacon Beacon = Beacons[Index];
    ResolveGoal(*Beacon.Name, true);
    const int32 Held = Algo::CountIf(Beacons, [](const FWarpBeacon& B){ return B.bOurs; });
    ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Beacon.Where, FShipCatalog::FactionAccent(Ours), 5.f);
    const FVector Front(60000, 0, 0);
    if (Index == 0) WarpGroup(Ours, {TEXT("scarab"), TEXT("sickle"), TEXT("sickle"), TEXT("scarab")}, Beacon.Where, Front);
    else if (Index == 1) WarpGroup(Ours, {TEXT("talon"), TEXT("calyx"), TEXT("talon")}, Beacon.Where, Front);
    else WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("sickle"), TEXT("nautilus")}, Beacon.Where, Front);
    CallReserve(2, Beacon.Where + FVector(-9000, 0, 0), Front);
    Announce(FString::Printf(TEXT("BEACON %s IS OURS  —  %d / 3"), *Beacon.Name, Held), TEXT("Katuri reinforcements are coming through."));
    if (Held == 1) Story(TEXT("Beacon"));
    if (Held == 2)
    {
        Phase = EMissionPhase::CombatWave2;
        After(5.f, [this]
        {
            WarpGroup(Theirs, {TEXT("corsair"), TEXT("bastion"), TEXT("halberd"), TEXT("corsair"), TEXT("halberd"), TEXT("hornet"), TEXT("hornet")}, FVector(78000, 26000, 0), BaseLocation);
            Announce(TEXT("TERRAN COUNTERSTRIKE"), TEXT("A battle group is moving to stop you taking the last beacon."));
        });
    }
}

void AMissionOneDirector::RunTimeline()
{
    TArray<TFunction<void()>> Due;
    for (int32 I = 0; I < Timeline.Num();)
    {
        if (Timeline[I].At > MissionElapsedSec) { ++I; continue; }
        Due.Add(MoveTemp(Timeline[I].Run));
        Timeline.RemoveAt(I);
    }
    for (const auto& Event : Due) Event();
}

void AMissionOneDirector::UpdateLateMission(float Dt)
{
    ActTime += Dt;
    ReserveDelay -= Dt;
    RunTimeline();

    TArray<FName, TInlineAllocator<4>> Expired;
    for (FMissionGoal& Goal : Goals)
        if (Goal.State == EGoalState::Active && Goal.TimeLeft >= 0.f && (Goal.TimeLeft -= Dt) <= 0.f)
        {
            Goal.TimeLeft = 0.f;
            Expired.Add(Goal.Id);
        }

    // Veterans held back from the first line fill gaps as it thins.
    const int32 Fleet = CountFleet();
    if (Reserve.Num() && Fleet < 7 && ReserveDelay <= 0.f)
    {
        ReserveDelay = 14.f;
        const int32 Sent = CallReserve(5, BaseLocation, FVector(20000, 0, 0));
        Announce(TEXT("VETERANS COMMITTED"), FString::Printf(TEXT("%d ships from the reserve are warping in to hold the line."), Sent));
    }
    else if (Fleet <= 0 && CurrentMission <= MissionMenu::Count)
    {
        return EnterEndPhase(EMissionPhase::Defeat, TEXT("FLEET LOST"), TEXT("No warship is left to carry on. Press R to Retry."));
    }

    switch (CurrentMission)
    {
    case 13: UpdateRescue(Dt); break;
    case 14: UpdateBeacons(Dt); break;
    case 15: UpdateHunt(Dt, Expired.Contains("sovereign")); break;
    case 16: UpdateLastStand(Dt, Expired.Contains("hold")); break;
    case SafePassage: UpdateSafePassage(Dt); break;
    case MissionMenu::Endless: UpdateEndless(Dt); break;
    case MissionMenu::School: UpdateSchool(Dt); break;
    case MissionMenu::Custom: UpdateBattle(Dt); break;
    default: CurrentMission > MissionMenu::Finale ? UpdateFirstContact(Dt) : UpdateCrown(Dt); break;
    }
    if (Expired.Contains("speed")) ResolveGoal("speed", false);
    if (Expired.Contains("hangar")) ResolveGoal("hangar", false);
}

// Mission 13: three stranded ships, raids while they wait, then a carrier hunt.
void AMissionOneDirector::UpdateRescue(float Dt)
{
    int32 Waiting = 0, Saved = 0;
    AAIShip* Next = nullptr;
    for (const auto& Ref : Marks)
    {
        AAIShip* Ship = Ref.Get();
        if (Act > 0) break;
        FMissionGoal* Goal = nullptr;
        for (FMissionGoal& G : Goals) if (G.bMark && G.Ship == Ref) Goal = &G;
        if (!Goal) continue;
        if (!Ship || Ship->bDestroyed) { ResolveGoal(Goal->Id, false); continue; }
        ++Waiting;
        if (!Next) Next = Ship;
        bool bClear = true;
        for (const auto& Foe : HostileShips)
            bClear &= !Foe.IsValid() || Foe->bDestroyed || FVector::Dist2D(Foe->GetActorLocation(), Ship->GetActorLocation()) > 30000.;
        Goal->Progress = FMath::Clamp(FMath::Max(0.f, Goal->Progress) + Dt/RepairSeconds*(bClear ? 1.f : -.25f), 0.f, 1.f);
        if (Goal->Progress < 1.f) continue;
        --Waiting;
        Ship->Behavior = EAIBehavior::Combat;
        Ship->IncomingDamageMultiplier = 1.f;
        Ship->CurrentShield = Ship->MaxShield;
        Ship->CurrentHull = FMath::Max(Ship->CurrentHull, Ship->MaxHull*.7f);
        ObjectiveStations.Remove(Ref);
        ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Ship->GetActorLocation(), FShipCatalog::FactionAccent(Ours), 5.f);
        Announce(Ship->DisplayName.ToUpper() + TEXT("  —  DRIVES ONLINE"), TEXT("They are back in the fight and joining your fleet."));
        if (!bFlagD) Story(TEXT("Saved"));
        bFlagD = true;
        ResolveGoal(Goal->Id, true);
    }
    for (const FMissionGoal& Goal : Goals) Saved += Goal.State == EGoalState::Done && Goal.Id != "hangar";

    if (Act == 0)
    {
        if (Next && (RaidTimer -= Dt) <= 0.f && RaidCount < 3)
        {
            ++RaidCount;
            RaidTimer = 26.f;
            const FVector At = Next->GetActorLocation();
            WarpGroup(Theirs, {TEXT("corsair"), TEXT("kestrel"), TEXT("kestrel")}, At + FVector(38000, At.Y > 0 ? 14000 : -14000, 0), At);
            Announce(TEXT("MORE HUNTERS"), FString::Printf(TEXT("Another pack is closing on %s."), *Next->DisplayName));
        }
        if (Waiting) return;
        if (!Saved) return EnterEndPhase(EMissionPhase::Defeat, TEXT("NO ONE CAME BACK"), TEXT("All three stranded ships were lost. Press R to Retry."));
        Act = 1;
        ActTime = 0.f;
        ObjectiveStations.Reset();
        Phase = EMissionPhase::CombatWave2;
        auto Carrier = WarpGroup(Theirs, {TEXT("halberd"), TEXT("haven"), TEXT("lancer"), TEXT("twinboom"), TEXT("bulwark"), TEXT("bulwark"), TEXT("twinboom")}, FVector(74000, 6000, 0), FVector::ZeroVector);
        FMissionGoal& Goal = AddGoal("hangar", TEXT("Sink the Haven before its escort arrives"), true, 0, 55.f);
        if (Carrier.Num() > 1) { Marks.Init(Carrier[1], 1); Goal.Ship = Carrier[1]; Goal.bMark = true; }
        Announce(TEXT("HUNTER CARRIER"), TEXT("The Haven that sent them is here. Sink it fast and its second squadron never launches."),
                 TEXT("Destroy the hunter carrier group"));
        Story(TEXT("Carrier"), 1.5f);
        return;
    }
    if (Act == 1)
    {
        const bool bSunk = !Marks.Num() || !Marks[0].IsValid() || Marks[0]->bDestroyed;
        if (bSunk) ResolveGoal("hangar", true);
        if (!bSunk && ActTime < 55.f) return;
        Act = 2;
        Phase = EMissionPhase::CombatWave3;
        const FVector Rear(92000, -34000, 0);
        if (bSunk) WarpGroup(Theirs, {TEXT("corsair"), TEXT("lancer"), TEXT("corsair"), TEXT("hornet")}, Rear, FVector::ZeroVector);
        else WarpGroup(Theirs, {TEXT("corsair"), TEXT("bastion"), TEXT("lancer"), TEXT("corsair"), TEXT("halberd"), TEXT("hornet"), TEXT("hornet"), TEXT("anvil")}, Rear, FVector::ZeroVector);
        WarpGroup(Ours, {TEXT("talon"), TEXT("calyx"), TEXT("sickle"), TEXT("sickle"), TEXT("talon")}, FVector(40000, 58000, 0), FVector(70000, 0, 0));
        CallReserve(3, FVector(28000, 62000, 0), FVector(70000, 0, 0));
        Announce(TEXT("HOME SQUADRON ARRIVING"), TEXT("The rescued crews called their friends. Catch the hunters between you."),
                 TEXT("Destroy the remaining hunters"));
        return;
    }
    if (GetAliveHostilesCount() == 0)
        WinLateMission(TEXT("ALL CLEAR  —  EVERY CREW ACCOUNTED FOR"));
}

// Mission 14: beacons call Terran patrols until taken, then bring our ships instead.
void AMissionOneDirector::UpdateBeacons(float Dt)
{
    TickBeacons(Dt);
    TArray<const FWarpBeacon*, TInlineAllocator<3>> Hostile;
    for (const FWarpBeacon& Beacon : Beacons) if (!Beacon.bOurs) Hostile.Add(&Beacon);
    if (Hostile.Num())
    {
        if ((RaidTimer -= Dt) > 0.f || GetAliveHostilesCount() > 22) return;
        RaidTimer = 27.f;
        const FWarpBeacon& From = *Hostile[RaidCount % Hostile.Num()];
        const FVector Gate = From.Where + FVector(16000, 0, 0);
        switch (RaidCount++ % 3)
        {
        case 0: WarpGroup(Theirs, {TEXT("kestrel"), TEXT("corsair"), TEXT("kestrel")}, Gate, BaseLocation); break;
        case 1: WarpGroup(Theirs, {TEXT("hornet"), TEXT("bulwark"), TEXT("hornet")}, Gate, BaseLocation); break;
        default: WarpGroup(Theirs, {TEXT("dart"), TEXT("halberd"), TEXT("dart")}, Gate, BaseLocation); break;
        }
        Announce(FString::Printf(TEXT("BEACON %s CALLED A PATROL"), *From.Name), TEXT("It will keep calling until you take it."));
        return;
    }
    if (Act == 0)
    {
        Act = 1;
        ResolveGoal("speed", true);
        Phase = EMissionPhase::CombatWave3;
        ObjectiveText = TEXT("Defend the network against the Terran response");
        After(5.f, [this]
        {
            Act = 2;
            WarpGroup(Theirs, {TEXT("lancer"), TEXT("haven"), TEXT("lancer"), TEXT("bulwark"), TEXT("twinboom"), TEXT("hornet"), TEXT("hornet"), TEXT("twinboom"), TEXT("hornet")}, FVector(96000, -12000, 0), BeaconSites[2]);
            CallReserve(4, BeaconSites[2] + FVector(-12000, 0, 0), FVector(96000, 0, 0));
            Announce(TEXT("THE NETWORK IS OURS"), TEXT("Command is sending a carrier group to take it back. Meet them at Gamma."));
            Story(TEXT("Counter"));
        });
    }
    if (Act == 2 && GetAliveHostilesCount() == 0)
        WinLateMission(TEXT("ALL CLEAR  —  THE ORION NETWORK IS OURS"));
}

// Mission 15: the flagship jumps away at two thirds and one third of its hull.
void AMissionOneDirector::UpdateHunt(float Dt, bool bEscaped)
{
    AAIShip* Flagship = BossOutpost.Get();
    const bool bDead = !Flagship || Flagship->bDestroyed;
    int32 Tenders = 0;
    for (const auto& Ref : Marks)
        if (Ref.IsValid() && !Ref->bDestroyed)
        {
            ++Tenders;
            if (!bDead) Ref->HomeLocation = Flagship->GetActorLocation();
        }
    if (FMissionGoal* Goal = FindGoal("tenders"); Goal && Goal->State == EGoalState::Active)
    {
        Goal->Count = Marks.Num() - Tenders;
        if (Act == 2 && !Tenders) ResolveGoal("tenders", true);
    }
    if (bDead)
    {
        if (Act < 3)
        {
            Act = 3;
            ResolveGoal("sovereign", true);
            ResolveGoal("tenders", Tenders == 0);
            for (const auto& Foe : HostileShips) if (Foe.IsValid() && !Foe->bDestroyed) Foe->TriggerWarpOut();
            Announce(TEXT("THE SOVEREIGN IS GONE"), TEXT("Their line has broken. The survivors are running."), TEXT("The Terran fleet is withdrawing"));
        }
        if (GetAliveHostilesCount() == 0) WinLateMission(TEXT("SOVEREIGN DESTROYED  —  SIRIUS PRIME AVENGED"));
        return;
    }
    if (bEscaped)
        return EnterEndPhase(EMissionPhase::Defeat, TEXT("THE SOVEREIGN ESCAPED"), TEXT("Its long-range drive finished charging. Press R to Retry."));

    Flagship->IncomingDamageMultiplier = Tenders ? .15f : 1.f;
    if (Tenders && !Flagship->bArriving) Flagship->CurrentShield = FMath::Min(Flagship->MaxShield, Flagship->CurrentShield + 40.f*Dt);
    if (Act >= 2 || Flagship->CurrentHull > Flagship->MaxHull*(Act ? .33f : .67f)) return;

    ++Act;
    const FVector Stop = SovereignStops[Act];
    ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Flagship->GetActorLocation(), FShipCatalog::FactionAccent(Theirs), 4.f);
    Flagship->SetActorLocation(Stop);
    Flagship->CurrentShield = Flagship->MaxShield;
    ASpaceEffectActor::WarpIn(Flagship, 1.6f);
    SpawnTenders(Stop);
    if (Act == 1)
    {
        Phase = EMissionPhase::CombatWave2;
        WarpGroup(Theirs, {TEXT("bulwark"), TEXT("lancer"), TEXT("bulwark"), TEXT("dart"), TEXT("dart"), TEXT("dart")}, Stop + FVector(-11000, -6000, 0), BaseLocation);
        CallReserve(3, FVector(-30000, 20000, 0), Stop);
        Announce(TEXT("THE SOVEREIGN JUMPED"), TEXT("Short hop, due east. Fresh tenders and escorts are forming up around it."));
        Story(TEXT("Jump"), .1f);
    }
    else
    {
        Phase = EMissionPhase::CombatWave3;
        WarpGroup(Theirs, {TEXT("anvil"), TEXT("lancer"), TEXT("halberd"), TEXT("anvil"), TEXT("twinboom"), TEXT("twinboom")}, Stop + FVector(-11000, 6000, 0), BaseLocation);
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("sickle"), TEXT("talon")}, Stop + FVector(20000, -40000, 0), Stop);
        if (FMissionGoal* Goal = FindGoal("sovereign")) Goal->TimeLeft = 100.f;
        Announce(TEXT("WOLFPACK IN POSITION"), TEXT("Our ambush wing guessed right. Finish the flagship before its long-range drive is charged."),
                 TEXT("Destroy the TFS Sovereign before it escapes"));
        Story(TEXT("Wolfpack"));
    }
}

// Mission 16: hold against timed attacks from every side, then counterattack.
void AMissionOneDirector::UpdateLastStand(float Dt, bool bReliefDue)
{
    if (!BossOutpost.IsValid() || BossOutpost->bDestroyed)
        return EnterEndPhase(EMissionPhase::Defeat, TEXT("THE LIGHT WENT OUT"), TEXT("Lantern Station was destroyed. Press R to Retry."));
    FMissionGoal* Tugs = FindGoal("tugs");
    int32 Live = 0;
    if (Tugs)
    {
        Tugs->Count = TransportsDestroyed;
        Tugs->bMark = false;
        double Nearest = TNumericLimits<double>::Max();
        for (const auto& Ref : HostileShips)
            if (Ref.IsValid() && Ref->bIsTransport && !Ref->bDestroyed && !Ref->bEscaped)
            {
                ++Live;
                const double D = FVector::Dist2D(Ref->GetActorLocation(), Lantern);
                if (D < Nearest && Tugs->State == EGoalState::Active) { Nearest = D; Tugs->Ship = Ref; Tugs->bMark = true; }
            }
        if (TransportsEscaped) ResolveGoal("tugs", false);
        else if (TransportsTotal >= 6 && !Live) ResolveGoal("tugs", true);
    }
    if (Act == 0)
    {
        // A cleared sky brings the next attack, and the relief fleet, sooner.
        FMissionGoal* Hold = FindGoal("hold");
        if (GetAliveHostilesCount() == 0 && Hold && !bReliefDue)
        {
            float Wait = Hold->TimeLeft;
            for (const FTimedEvent& Event : Timeline) Wait = FMath::Min(Wait, Event.At - MissionElapsedSec);
            Wait = FMath::Max(0.f, Wait - 2.f);
            for (FTimedEvent& Event : Timeline) Event.At -= Wait;
            Hold->TimeLeft -= Wait;
        }
        if (!bReliefDue) return;
        Act = 1;
        ActTime = 0.f;
        ResolveGoal("hold", true);
        Phase = EMissionPhase::CombatWave3;
        WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("chrysalis"), TEXT("talon")}, FVector(20000, -62000, 0), FVector(70000, 20000, 0));
        CallReserve(4, FVector(4000, -62000, 0), FVector(70000, 20000, 0));
        const auto Command = WarpGroup(Theirs, {TEXT("lancer"), TEXT("bastion"), TEXT("haven"), TEXT("twinboom"), TEXT("hornet"), TEXT("hornet"), TEXT("hornet")}, FVector(82000, 30000, 0), Lantern);
        FMissionGoal& Goal = AddGoal("command", TEXT("Destroy the command carrier"), false);
        if (Command.Num() > 2) { Goal.Ship = Command[2]; Goal.bMark = true; Marks.Init(Command[2], 1); }
        Announce(TEXT("RELIEF FLEET ON STATION"), TEXT("You held. Now break their command group before it can withdraw."),
                 TEXT("Counterattack: destroy the command group"));
        Story(TEXT("Relief"));
        return;
    }
    if (!Marks.Num() || !Marks[0].IsValid() || Marks[0]->bDestroyed) ResolveGoal("command", true);
    if (GetAliveHostilesCount() == 0) WinLateMission(TEXT("ALL CLEAR  —  THE LANTERN STILL BURNS"));
}

// Mission 18: pylons, fortress, then the last armada. Each breach changes both sides.
void AMissionOneDirector::UpdateCrown(float Dt)
{
    AAIShip* Fort = BossOutpost.Get();
    const bool bFallen = !Fort || Fort->bDestroyed;
    const int32 Standing = Algo::CountIf(Marks, [](const auto& Ref){ return Ref.IsValid() && !Ref->bDestroyed; });
    const int32 Down = 3 - Standing;
    if (FMissionGoal* Goal = FindGoal("pylons")) Goal->Count = Down;
    if (!bFallen) Fort->IncomingDamageMultiplier = Standing ? .1f : 1.f;

    while (Act < Down && Act < 3)
    {
        ++Act;
        if (Act == 1)
        {
            Phase = EMissionPhase::CombatWave2;
            WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("calyx"), TEXT("sickle"), TEXT("talon"), TEXT("sickle"), TEXT("talon")}, FVector(34000, -88000, 0), Crown);
            WarpGroup(Theirs, {TEXT("lancer"), TEXT("bastion"), TEXT("lancer"), TEXT("bulwark"), TEXT("twinboom"), TEXT("bulwark")}, FVector(84000, 34000, 0), BaseLocation);
            Announce(TEXT("FIRST PYLON DOWN"), TEXT("Our second fleet is striking from the west. Terran reserves are answering."));
            Story(TEXT("Pylon"));
        }
        else if (Act == 2)
        {
            AddGoal("tugs", TEXT("Stop the reactor tugs"), true);
            SpawnTugs(4, TEXT("Reactor Tug"), FVector(112000, 46000, 0), Crown);
            WarpGroup(Theirs, {TEXT("corsair"), TEXT("halberd"), TEXT("corsair")}, FVector(102000, 42000, 0), Crown);
            CallReserve(4, FVector(-10000, 0, 0), Crown);
            Announce(TEXT("REACTOR TUGS INBOUND"), TEXT("Each tug that docks repairs the fortress. Cut them off or finish the last pylon."));
        }
        else
        {
            ResolveGoal("pylons", true);
            ObjectiveStations.Reset();
            if (!bFallen) ObjectiveStations.Add(Fort);
            StationGroupLabel = TEXT("CROWN FORTRESS");
            if (FMissionGoal* Goal = FindGoal("crown")) Goal->bMark = true;
            Announce(TEXT("THE CROWN IS EXPOSED"), TEXT("The shield is gone. All ships, bring down the fortress!"), TEXT("Destroy the Crown Fortress"));
            Story(TEXT("Exposed"));
        }
    }
    if (FMissionGoal* Tugs = FindGoal("tugs"))
    {
        Tugs->Count = TransportsDestroyed;
        if (TransportsEscaped) ResolveGoal("tugs", false);
        else if (TransportsDestroyed >= 4) ResolveGoal("tugs", true);
    }
    if (bFallen && Act == 3)
    {
        Act = 4;
        ActTime = 0.f;
        ResolveGoal("crown", true);
        ResolveGoal("tugs", TransportsEscaped == 0);
        Phase = EMissionPhase::CombatWave3;
        After(3.f, [this]
        {
            Act = 5;
            auto Last = WarpGroup(Theirs, {TEXT("lancer"), TEXT("bastion"), TEXT("haven"), TEXT("lancer"), TEXT("twinboom"), TEXT("hornet"), TEXT("hornet"), TEXT("twinboom"), TEXT("hornet"), TEXT("corsair"), TEXT("corsair"), TEXT("hornet")}, FVector(104000, 16000, 0), Crown);
            FMissionGoal& Goal = AddGoal("heir", TEXT("Destroy the TFS Heir Apparent"), false);
            if (Last.Num() > 1)
            {
                AAIShip* Heir = Last[1];
                Heir->DisplayName = TEXT("TFS Heir Apparent");
                Heir->SetDurability(1300.f, 800.f);
                Heir->bIsBossOutpost = true;
                BossOutpost = Heir;
                Goal.Ship = Heir;
                Goal.bMark = true;
            }
            WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("nautilus"), TEXT("sickle")}, FVector(40000, 74000, 0), FVector(104000, 16000, 0));
            CallReserve(6, FVector(10000, 30000, 0), FVector(104000, 16000, 0));
            Announce(TEXT("THE LAST ARMADA"), TEXT("Everything they have left is coming through. So is everything we have."),
                     TEXT("Destroy the last Terran armada"));
            After(9.f, [this]
            {
                Story(TEXT("Armada"), 0.f);
                After(5.f, [this]{ WithdrawEscorts(5); });
            });
        });
    }
    if (Act == 5)
    {
        if (bFallen) ResolveGoal("heir", true);
        if (GetAliveHostilesCount() == 0) WinLateMission(TEXT("THE CROWN HAS FALLEN  —  THE WAR IS OVER"));
    }
}

// Small Terran ships break off and jump away.
void AMissionOneDirector::WithdrawEscorts(int32 Number)
{
    for (const auto& Foe : HostileShips)
    {
        if (Number <= 0) return;
        if (!Foe.IsValid() || Foe->bDestroyed || Foe->bEscaped || Foe->bArriving || Foe->bIsTransport || Foe->IsStationary()
            || Foe->GetShipLengthCm() > 4000.f) continue;
        Foe->TriggerWarpOut();
        --Number;
    }
}

void AMissionOneDirector::WinLateMission(const FString& Title)
{
    EnterEndPhase(EMissionPhase::Victory, Title, CurrentMission < MissionMenu::Count ?
        FString::Printf(TEXT("Press SPACE for Mission %d: %s (or R to Replay)."), CurrentMission + 1, MissionMenu::Missions[CurrentMission].Name) :
        FString(TEXT("The sky over Sirius Prime is clear, and two peoples keep it that way. Press R to Replay or M for Missions.")));
    StartEpilogue();
}

float AMissionOneDirector::GoalGrade() const
{
    int32 Done = 0;
    for (const FMissionGoal& Goal : Goals) Done += Goal.State == EGoalState::Done;
    return Goals.Num() ? float(Done)/Goals.Num() : 1.f;
}
