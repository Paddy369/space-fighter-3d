// Missions 19-21, after the war: the Syrrith take root over Sirius Prime, the Ozuun wake to stop
// them, and the last battle ends when one of the two is broken.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "MissionMenu.h"
#include "ShipCatalog.h"
#include "SpaceEffectActor.h"

namespace
{
    constexpr EShipFaction Ours = EShipFaction::Katuri, Green = EShipFaction::Syrrith, Stone = EShipFaction::Ozuun;
    const FVector Soil(-34000, 0, 0); // Where the seeds come down in mission 19.
    constexpr int32 SeedsTotal = 9, SeedsLost = 5;
    const FVector Front(20000, 0, 0); // Between the two fleets of mission 20.
    const FVector Tree(34000, -44000, 0), Obelisk(38000, 46000, 0);

    bool IsDown(const TWeakObjectPtr<AAIShip>& Ship) { return !Ship.IsValid() || Ship->bDestroyed; }
}

void AMissionOneDirector::SetupFirstContact()
{
    const FVector Base = BaseLocation;
    if (CurrentMission == Garden)
    {
        WarpGroup(Ours, {TEXT("sickle"), TEXT("nautilus"), TEXT("manta"), TEXT("sickle"), TEXT("talon"), TEXT("scarab"), TEXT("scarab"), TEXT("calyx")}, Base + FVector(9000, 0, 0), FVector::ZeroVector);
        AddGoal("seeds", FString::Printf(TEXT("Stop the seed ships  -  %d may land"), SeedsLost - 1), false);
        AddGoal("bare", TEXT("Let no seed take root"), true);
        WarpGroup(Green, {TEXT("thistle"), TEXT("thorn"), TEXT("thorn"), TEXT("thistle"), TEXT("thorn"), TEXT("thorn")}, FVector(30000, -12000, 0), Base);
        SpawnSeeds(FVector(52000, 14000, 0));
        After(22.f, [this]
        {
            SpawnSeeds(FVector(30000, -54000, 0));
            WarpGroup(Green, {TEXT("willow"), TEXT("thorn"), TEXT("foxglove"), TEXT("thorn")}, FVector(38000, -46000, 0), Soil);
            Announce(TEXT("SECOND SOWING  -  WEST"), TEXT("Three more seeds under escort. Their shields are strong, their hulls are not."));
            Story(TEXT("Sowing"));
        });
        After(46.f, [this]
        {
            SpawnSeeds(FVector(26000, 58000, 0));
            WarpGroup(Green, {TEXT("briar"), TEXT("willow"), TEXT("briar"), TEXT("thistle")}, FVector(34000, 52000, 0), Soil);
            Announce(TEXT("THIRD SOWING  -  EAST"), TEXT("Briars burn in a straight line. Leave it, then hit them while they cool."));
        });
        Announce(TEXT("THE GARDEN"), TEXT("Something has started to grow over Sirius Prime. Stop the seed ships before they come down."),
                 TEXT("Destroy the Syrrith seed ships"));
        return;
    }
    if (CurrentMission == Hollow)
    {
        StationGroupLabel = TEXT("FLAGSHIPS");
        WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("nautilus"), TEXT("talon"), TEXT("scarab"), TEXT("scarab")}, Base + FVector(9000, 0, 0), Front);
        // Captain Voss keeps her promise.
        WarpGroup(Ours, {TEXT("halberd"), TEXT("corsair"), TEXT("lancer"), TEXT("corsair")}, Base + FVector(2000, 17000, 0), Front);
        auto Lead = [this](EShipFaction Side, const TArray<const TCHAR*>& Keys, const FVector& Where, const TCHAR* Name, FName Id, float Hull, float Shield)
        {
            const auto Line = WarpGroup(Side, Keys, Where, Front);
            if (!Line.Num()) return;
            AAIShip* Flagship = Line[0];
            Flagship->DisplayName = Name;
            Flagship->SetDurability(Hull, Shield);
            Flagship->bIsBossOutpost = true;
            FMissionGoal& Goal = AddGoal(Id, FString(TEXT("Destroy ")) + Name, false);
            Goal.Ship = Flagship;
            Goal.bMark = true;
            Marks.Add(Flagship);
            ObjectiveStations.Add(Flagship);
        };
        Lead(Green, {TEXT("hemlock"), TEXT("willow"), TEXT("yew"), TEXT("thistle"), TEXT("thistle"), TEXT("foxglove"), TEXT("thorn"), TEXT("thorn"), TEXT("briar")},
             Front + FVector(6000, -40000, 0), TEXT("Three Hearts"), "hearts", 2200.f, 2400.f);
        Lead(Stone, {TEXT("onyx"), TEXT("obsidian"), TEXT("basalt"), TEXT("beryl"), TEXT("beryl"), TEXT("jasper"), TEXT("flint"), TEXT("flint"), TEXT("garnet")},
             Front + FVector(6000, 40000, 0), TEXT("the First Cut"), "cut", 3600.f, 1100.f);
        AddGoal("speed", TEXT("Sink both within two minutes"), true, 0, 120.f);
        After(9.f, [this]{ Story(TEXT("Wake"), 0.f); });
        Announce(TEXT("THE HOLLOW"), TEXT("The Syrrith and the Ozuun are at war, and we are in the middle. They shoot at each other too. Use it."),
                 TEXT("Destroy both flagships"));
        return;
    }

    StationGroupLabel = TEXT("THE TREE AND THE STONE");
    WarpGroup(Ours, {TEXT("sickle"), TEXT("manta"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon"), TEXT("nautilus"), TEXT("manta"), TEXT("talon"), TEXT("chrysalis"), TEXT("sickle")}, Base + FVector(11000, -9000, 0), Front);
    WarpGroup(Ours, {TEXT("lancer"), TEXT("bastion"), TEXT("halberd"), TEXT("corsair"), TEXT("corsair"), TEXT("twinboom")}, Base + FVector(11000, 15000, 0), Front);
    // Each station is out of reach while the battleship that guards it lives.
    auto Root = [this](const TCHAR* Key, EShipFaction Side, const FVector& Where, const TCHAR* Name)
    {
        AAIShip* Station = SpawnFleetShip(Key, Side, Where, (BaseLocation - Where).Rotation(), false, false, Name);
        if (!Station) return;
        Station->bIsBossOutpost = true;
        const FShipSpec* Hull = FShipCatalog::Find(Key);
        Station->SetDurability(Hull->MaxHull*1.8f, Hull->MaxShield*1.8f);
        Station->IncomingDamageMultiplier = .1f;
        Marks.Add(Station);
        ObjectiveStations.Add(Station);
    };
    auto Guard = [this](const TArray<const TCHAR*>& Keys, EShipFaction Side, const FVector& Where, const TCHAR* Name, FName Id, const TCHAR* Text, float Hull, float Shield)
    {
        const auto Line = WarpGroup(Side, Keys, Where, Front);
        if (!Line.Num()) return;
        Line[0]->DisplayName = Name;
        Line[0]->SetDurability(Hull, Shield);
        FMissionGoal& Goal = AddGoal(Id, Text, false);
        Goal.Ship = Line[0];
        Goal.bMark = true;
        Marks.Add(Line[0]);
    };
    Root(TEXT("banyan"), Green, Tree, TEXT("the First Tree"));
    Root(TEXT("monolith"), Stone, Obelisk, TEXT("the Last Stone"));
    Guard({TEXT("hemlock"), TEXT("yew"), TEXT("willow"), TEXT("thistle"), TEXT("thistle"), TEXT("foxglove"), TEXT("thorn"), TEXT("thorn")}, Green, Tree + FVector(-6000, 19000, 0), TEXT("Root Warden"), "rootward", TEXT("Open the Tree: destroy the Root Warden"), 2400.f, 2600.f);
    Guard({TEXT("onyx"), TEXT("basalt"), TEXT("obsidian"), TEXT("beryl"), TEXT("beryl"), TEXT("jasper"), TEXT("flint"), TEXT("flint")}, Stone, Obelisk + FVector(-6000, -19000, 0), TEXT("Vow Keeper"), "vowkeeper", TEXT("or open the Stone: destroy the Vow Keeper"), 4000.f, 1200.f);
    AddGoal("choice", TEXT("Destroy the First Tree or the Last Stone"), false);
    AddGoal("speed", TEXT("Decide it within two and a half minutes"), true, 0, 150.f);
    After(10.f, [this]{ Story(TEXT("Stone"), 0.f); });
    After(34.f, [this]
    {
        if (Act) return;
        WarpGroup(Green, {TEXT("lotus"), TEXT("briar"), TEXT("briar")}, Tree + FVector(34000, 6000, 0), Front);
        WarpGroup(Stone, {TEXT("geode"), TEXT("garnet"), TEXT("garnet")}, Obelisk + FVector(34000, -6000, 0), Front);
        Announce(TEXT("BOTH CARRIERS HAVE OPENED"), TEXT("A Lotus in the west, a Geode in the east. Break their bays or finish one side."));
        Story(TEXT("Carriers"));
    });
    After(62.f, [this]
    {
        if (Act) return;
        CallReserve(6, BaseLocation, Front);
        WarpGroup(Green, {TEXT("yew"), TEXT("willow"), TEXT("thistle"), TEXT("foxglove")}, Tree + FVector(26000, 0, 0), Front);
        WarpGroup(Stone, {TEXT("basalt"), TEXT("obsidian"), TEXT("beryl"), TEXT("jasper")}, Obelisk + FVector(26000, 0, 0), Front);
        Announce(TEXT("THEY ARE SENDING EVERYTHING"), TEXT("Destroyers on either side. One of the two stations has to fall."));
    });
    Announce(TEXT("FOUR FLEETS"), TEXT("If one of them falls, the other has no reason to stay. A battleship guards each. Choose, and strike together."),
             TEXT("Destroy the First Tree or the Last Stone"));
}

// Three transports that fall towards the planet.
void AMissionOneDirector::SpawnSeeds(const FVector& From)
{
    const FVector Away = (From - Soil).GetSafeNormal2D(), Across(-Away.Y, Away.X, 0);
    for (int32 I = -1; I <= 1; ++I)
    {
        AAIShip* Seed = SpawnFleetShip(TEXT("samara"), Green, From + Across*I*7000., (-Away).Rotation(), false, false, TEXT("Seed Ship"));
        if (!Seed) continue;
        Seed->Behavior = EAIBehavior::TransportRun;
        Seed->JumpPointLocation = Soil + Across*I*4000.;
        ++TransportsTotal;
    }
}

void AMissionOneDirector::UpdateFirstContact(float Dt)
{
    if (CurrentMission == Garden) return UpdateGarden();
    if (CurrentMission == Hollow) return UpdateHollow();

    // Mission 21: one of the two stations falls and the other side goes home.
    if (Act == 0)
    {
        const bool bTree = IsDown(Marks[0]), bStone = IsDown(Marks[1]);
        for (int32 I = 0; I < 2; ++I)
        {
            AAIShip* Station = Marks[I].Get();
            if (!Station || Station->IncomingDamageMultiplier > .5f || !IsDown(Marks[I+2])) continue;
            Station->IncomingDamageMultiplier = 1.f;
            FMissionGoal* Goal = FindGoal(I ? "vowkeeper" : "rootward");
            Goal->bMark = false;
            ResolveGoal(Goal->Id, true);
            ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Station->GetActorLocation(), FShipCatalog::FactionAccent(Station->Faction), 9.f);
            CallReserve(4, BaseLocation, Front);
            Announce(I ? TEXT("THE STONE IS OPEN") : TEXT("THE TREE IS OPEN"), TEXT("Its guardian is gone. Every gun on that station, now."));
        }
        if (!bTree && !bStone) return;
        Act = 1;
        ActTime = 0.f;
        Phase = EMissionPhase::CombatWave3;
        // The way not taken does not count against the grade.
        Goals.RemoveAll([](const FMissionGoal& Goal){ return Goal.State == EGoalState::Active && (Goal.Id == "rootward" || Goal.Id == "vowkeeper"); });
        ResolveGoal("choice", true);
        ResolveGoal("speed", true);
        const EShipFaction Leaving = bTree ? Stone : Green;
        if (!(bTree && bStone))
        {
            AAIShip* Left = Marks[bTree ? 1 : 0].Get();
            ASpaceEffectActor::SpawnShieldRipple(GetWorld(), Left->GetActorLocation(), FShipCatalog::FactionAccent(Leaving), 12.f);
        }
        for (const auto& Foe : TArray(HostileShips))
            if (Foe.IsValid() && !Foe->bDestroyed && Foe->Faction == Leaving) Foe->TriggerWarpOut();
        AddGoal("rest", TEXT("Clear what is left"), false);
        Announce(bTree ? TEXT("THE TREE HAS FALLEN") : TEXT("THE STONE IS SILENT"),
                 bTree ? TEXT("The Ozuun have what they came for. They are leaving. Finish the rest.") : TEXT("The Syrrith are folding their blades. They are leaving. Finish the rest."),
                 TEXT("Clear the last hostile ships"));
        if (bTree) Story(TEXT("TreeDown"));
        else Story(TEXT("StoneDown"));
        return;
    }
    if (GetAliveHostilesCount() == 0)
    {
        ResolveGoal("rest", true);
        WinLateMission(TEXT("FOUR FLEETS, ONE SKY"));
    }
}

// Mission 19: three sowings, then the carrier that brought them.
void AMissionOneDirector::UpdateGarden()
{
    FMissionGoal* Seeds = FindGoal("seeds");
    if (TransportsEscaped) ResolveGoal("bare", false);
    if (TransportsEscaped >= SeedsLost)
        return EnterEndPhase(EMissionPhase::Defeat, TEXT("THE GARDEN HAS TAKEN ROOT"), TEXT("Sirius Prime belongs to the Syrrith now. Press R to Retry."));
    if (Act == 0)
    {
        // Mark the seed that is closest to the ground.
        double Nearest = TNumericLimits<double>::Max();
        int32 Flying = 0;
        Seeds->Needed = SeedsTotal;
        Seeds->Count = TransportsDestroyed;
        Seeds->bMark = false;
        for (const auto& Ref : HostileShips)
        {
            if (IsDown(Ref) || !Ref->bIsTransport || Ref->bEscaped) continue;
            ++Flying;
            const double Left = FVector::Dist2D(Ref->GetActorLocation(), Soil);
            if (Left < Nearest) { Nearest = Left; Seeds->Ship = Ref; Seeds->bMark = true; }
        }
        // An empty sky brings the next sowing early.
        if (!GetAliveHostilesCount())
            for (FTimedEvent& Event : Timeline) Event.At = FMath::Min(Event.At, MissionElapsedSec + 2.f + 20.f*(&Event - &Timeline[0]));
        if (TransportsTotal < SeedsTotal || Flying) return;
        Act = 1;
        ActTime = 0.f;
        Phase = EMissionPhase::CombatWave2;
        ResolveGoal("seeds", true);
        ResolveGoal("bare", true);
        WarpGroup(Ours, {TEXT("sickle"), TEXT("talon"), TEXT("nautilus"), TEXT("sickle")}, FVector(-20000, -58000, 0), FVector(50000, 0, 0));
        CallReserve(4, BaseLocation, FVector(50000, 0, 0));
        const auto Line = WarpGroup(Green, {TEXT("lotus"), TEXT("yew"), TEXT("willow"), TEXT("briar"), TEXT("thistle"), TEXT("thistle"), TEXT("foxglove")}, FVector(74000, 6000, 0), Soil);
        FMissionGoal& Goal = AddGoal("lotus", TEXT("Destroy the Lotus"), false);
        if (Line.Num()) { Goal.Ship = Line[0]; Goal.bMark = true; Marks.Init(Line[0], 1); }
        Announce(TEXT("THE FLOWER BEHIND THE SEEDS"), TEXT("A carrier larger than any of ours is opening. Stop it before it sows again."), TEXT("Destroy the Syrrith Lotus"));
        Story(TEXT("Lotus"));
        return;
    }
    if (!Marks.Num() || IsDown(Marks[0])) ResolveGoal("lotus", true);
    if (GetAliveHostilesCount() == 0) WinLateMission(TEXT("THE SKY OVER SIRIUS PRIME IS OURS"));
}

// Mission 20: two flagships. When the first one falls, the other side grows bold.
void AMissionOneDirector::UpdateHollow()
{
    const bool bHearts = IsDown(Marks[0]), bCut = IsDown(Marks[1]);
    if (bHearts) ResolveGoal("hearts", true);
    if (bCut) ResolveGoal("cut", true);
    if (Act == 0 && (bHearts || bCut))
    {
        Act = 1;
        ActTime = 0.f;
        Phase = EMissionPhase::CombatWave2;
        CallReserve(5, BaseLocation, Front);
        if (!(bHearts && bCut))
        {
            if (bHearts) WarpGroup(Stone, {TEXT("basalt"), TEXT("garnet"), TEXT("garnet"), TEXT("jasper"), TEXT("flint"), TEXT("flint")}, Front + FVector(44000, 30000, 0), Front);
            else WarpGroup(Green, {TEXT("yew"), TEXT("briar"), TEXT("briar"), TEXT("foxglove"), TEXT("thorn"), TEXT("thorn")}, Front + FVector(44000, -30000, 0), Front);
            Announce(bHearts ? TEXT("THREE HEARTS HAVE STOPPED") : TEXT("THE FIRST CUT IS BROKEN"),
                     TEXT("The other side takes it for weakness and sends more ships. Finish their flagship."));
            if (bHearts) Story(TEXT("Hearts"));
            else Story(TEXT("Cut"));
        }
    }
    if (!bHearts || !bCut) return;
    ResolveGoal("speed", true);
    if (GetAliveHostilesCount() == 0) WinLateMission(TEXT("THE HOLLOW IS QUIET AGAIN"));
}
