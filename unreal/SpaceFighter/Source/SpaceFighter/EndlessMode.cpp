// The Long Night: an endless simulation. Each wave has a larger budget to buy ships with.
#include "MissionOneDirector.h"

#include "SafeSave.h"
#include "AIShip.h"
#include "BattleAudio.h"
#include "FighterPawn.h"
#include "FleetCheckpoint.h"
#include "GameConfig.h"
#include "Kismet/GameplayStatics.h"
#include "MissionMenu.h"
#include "PilotRefits.h"

namespace
{
    using namespace WaveShips;
    struct FOffer { const TCHAR* Key; int32 Cost; int32 FromWave; int32 Weight; int32 Kind; };
    TConstArrayView<FOffer> OffersOf(EShipFaction Side)
    {
        static const FOffer Terrans[] = {
            {TEXT("dart"), 1, 1, 10, Fighter}, {TEXT("kestrel"), 2, 1, 10, Fighter | Screen}, {TEXT("hornet"), 2, 2, 9, Fighter | Bomber},
            {TEXT("corsair"), 3, 3, 8, Fighter | Line}, {TEXT("anvil"), 4, 4, 6, Bomber}, {TEXT("twinboom"), 5, 5, 6, Bomber},
            {TEXT("bulwark"), 5, 6, 5, Bomber}, {TEXT("halberd"), 8, 7, 5, Line | Screen}, {TEXT("lancer"), 10, 9, 4, Line},
            {TEXT("bastion"), 15, 11, 3, Line},
        };
        static const FOffer Syrrith[] = {
            {TEXT("thorn"), 1, 1, 10, Fighter | Screen}, {TEXT("thistle"), 3, 2, 9, Fighter | Bomber}, {TEXT("foxglove"), 4, 4, 6, Bomber},
            {TEXT("briar"), 5, 5, 6, Bomber}, {TEXT("willow"), 8, 7, 5, Line | Screen}, {TEXT("yew"), 10, 9, 4, Line},
            {TEXT("hemlock"), 15, 11, 3, Line},
        };
        static const FOffer Ozuun[] = {
            {TEXT("flint"), 1, 1, 10, Fighter | Screen}, {TEXT("beryl"), 3, 2, 9, Fighter | Bomber}, {TEXT("jasper"), 5, 4, 6, Bomber},
            {TEXT("garnet"), 5, 5, 6, Bomber}, {TEXT("obsidian"), 8, 7, 5, Line | Screen}, {TEXT("basalt"), 10, 9, 4, Line},
            {TEXT("onyx"), 16, 11, 3, Line},
        };
        static const FOffer Aureans[] = {
            {TEXT("glint"), 1, 1, 10, Fighter | Screen}, {TEXT("shard"), 2, 1, 10, Fighter}, {TEXT("halo"), 4, 3, 8, Fighter | Bomber},
            {TEXT("eclipse"), 5, 7, 7, Fighter | Line}, {TEXT("scepter"), 5, 7, 6, Bomber}, {TEXT("obelisk"), 8, 7, 5, Line | Screen},
            {TEXT("corona"), 11, 11, 4, Line}, {TEXT("zenith"), 16, 11, 3, Line},
        };
        return Side == EShipFaction::Syrrith ? MakeArrayView(Syrrith) : Side == EShipFaction::Ozuun ? MakeArrayView(Ozuun) :
            Side == EShipFaction::Aurean ? MakeArrayView(Aureans) : MakeArrayView(Terrans);
    }
    constexpr int32 GroupSize = 8;
    constexpr int32 MaxShips = 30;    // The budget buys heavier ships once a wave is this crowded.
    constexpr int32 FleetLimit = 14;
    constexpr float SpawnDistance = 46000.f;
}

void AMissionOneDirector::SetupEndless()
{
    EndlessWave = 0;
    EndlessPlace = INDEX_NONE;
    WarpGroup(EShipFaction::Katuri, {TEXT("sickle"), TEXT("nautilus"), TEXT("nautilus"), TEXT("sickle"), TEXT("talon")},
              BaseLocation + FVector(9000, 0, 0), BaseLocation + FVector(60000, 0, 0));
    AddGoal("wave", FString(), false);
    StartEndlessWave();
}

const TCHAR* WaveShips::Carrier(EShipFaction Side)
{
    return Side == EShipFaction::Syrrith ? TEXT("lotus") : Side == EShipFaction::Ozuun ? TEXT("geode") :
        Side == EShipFaction::Aurean ? TEXT("solstice") : TEXT("haven");
}

// Spends a budget on ships of one faction. Kinds limits what is on offer.
void AMissionOneDirector::BuyShips(EShipFaction Side, int32 Budget, int32 Wave, int32 Kinds, TArray<const TCHAR*>& Ships)
{
    const TConstArrayView<FOffer> Offers = OffersOf(Side);
    while (Budget > 0 && Ships.Num() < MaxShips)
    {
        // Keep enough back to fill the wave, but spend the rest on the largest hulls it can afford.
        const int32 Floor = Budget / FMath::Max(1, MaxShips - Ships.Num());
        int32 Total = 0, Dearest = 0;
        auto Offered = [&](const FOffer& Ship) { return Ship.FromWave <= Wave && Ship.Cost <= Budget && (Ship.Kind & Kinds); };
        for (const FOffer& Ship : Offers) if (Offered(Ship)) Dearest = FMath::Max(Dearest, Ship.Cost);
        auto Fits = [&](const FOffer& Ship) { return Offered(Ship) && Ship.Cost >= FMath::Min(Floor, Dearest); };
        for (const FOffer& Ship : Offers) if (Fits(Ship)) Total += Ship.Weight;
        if (!Total) break;
        int32 Roll = FMath::RandRange(0, Total - 1);
        for (const FOffer& Ship : Offers)
        {
            if (!Fits(Ship) || (Roll -= Ship.Weight) >= 0) continue;
            Ships.Add(Ship.Key);
            Budget -= Ship.Cost;
            break;
        }
    }
}

// Warps the ships in around the pilot, the first time always ahead. Returns the middle.
FVector AMissionOneDirector::SpawnWave(EShipFaction Side, const TArray<const TCHAR*>& Ships, int32 MinGroups)
{
    const FVector Pilot = MissionElapsedSec > 0.f ? ObjectiveCentre() : BaseLocation;
    const FVector Centre = Pilot.GetClampedToMaxSize2D(60000.);
    const int32 Groups = FMath::Max(MinGroups, FMath::DivideAndRoundUp(Ships.Num(), GroupSize));
    const float First = MissionElapsedSec > 0.f ? FMath::FRandRange(0.f, 360.f) : 0.f;
    for (int32 G = 0; G < Groups; ++G)
    {
        TArray<const TCHAR*> Group;
        for (int32 I = G; I < Ships.Num(); I += Groups) Group.Add(Ships[I]);
        const FVector Way = FVector::ForwardVector.RotateAngleAxis(First + 360.f*G/Groups, FVector::UpVector);
        if (Group.Num()) WarpGroup(Side, Group, Centre + Way*SpawnDistance, Centre);
    }
    return Centre;
}

void AMissionOneDirector::StartEndlessWave()
{
    const int32 Wave = ++EndlessWave;
    // Every fourth wave, from the third on, is an Aurean raid. From wave 6 on the Syrrith come before it and the Ozuun after.
    constexpr EShipFaction Turns[] = {EShipFaction::Ozuun, EShipFaction::Terran, EShipFaction::Syrrith, EShipFaction::Aurean};
    const EShipFaction Side = Wave < 6 && Wave != 3 ? EShipFaction::Terran : Turns[Wave % 4];
    TArray<const TCHAR*> Ships;
    // A carrier leads every fifth wave.
    if (Wave % 5 == 0)
    {
        for (int32 I = 0; I < FMath::Min(3, Wave/5); ++I) Ships.Add(Carrier(Side));
        Story(TEXT("Carrier"), 1.f);
    }
    BuyShips(Side, 6 + 5*Wave + Wave*Wave*2/3, Wave, Any, Ships);
    const FVector Centre = SpawnWave(Side, Ships, Wave < 3 ? 1 : Wave < 8 ? 2 : 3);
    // Rook is part of the simulation too.
    if (Wave % 5 == 4)
    {
        if (SpawnAce(Centre + FVector(0, -SpawnDistance, 0), FMath::Min(1400.f, 320.f + 60.f*Wave), FMath::Min(900.f, 180.f + 40.f*Wave), true))
            Story(TEXT("Ace"), .6f);
    }
    EndlessShips = GetAliveHostilesCount();
    EndlessBreak = 0.f;
    FMissionGoal& Goal = *FindGoal("wave");
    Goal.Text = FString::Printf(TEXT("Destroy wave %d"), Wave);
    Goal.Count = 0;
    Goal.Needed = EndlessShips;
    Announce(FString::Printf(TEXT("WAVE %d%s"), Wave, Side == EShipFaction::Aurean ? TEXT("  —  AUREAN RAID") : TEXT("")),
             FString::Printf(TEXT("%d %s ships are warping in."), EndlessShips, Factions::Name(Side)),
             FString::Printf(TEXT("The Long Night  /  Survive wave %d"), Wave));
    UE_LOG(LogTemp, Display, TEXT("Endless wave %d at %.0fs with %d ships, fleet %d"), Wave, MissionElapsedSec, EndlessShips, GetAliveAlliesCount());
}

// Keeps the goal up to date. True once the wave is destroyed.
bool AMissionOneDirector::CountWave()
{
    FMissionGoal& Goal = *FindGoal("wave");
    const int32 Left = GetAliveHostilesCount();
    Goal.Needed = FMath::Max(Goal.Needed, Left); // Carriers launch more.
    Goal.Count = Goal.Needed - Left;
    return !Left;
}

void AMissionOneDirector::UpdateEndless(float Dt)
{
    const bool bCleared = CountWave();
    if (EndlessBreak > 0.f)
    {
        if ((EndlessBreak -= Dt) <= 0.f) StartEndlessWave();
        return;
    }
    if (!bCleared) return;

    EndlessBreak = 5.f;
    const int32 Bonus = 500*EndlessWave;
    Score += Bonus;
    FString Reward = TEXT("Hull and shield repaired.");
    AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    if (Player && EndlessWave % 2 == 0)
    {
        const TArray<int32> Choice = PilotRefits::Offer(EndlessWave, Player->Refits);
        if (Choice.Num())
        {
            const PilotRefits::FRefit& Refit = PilotRefits::All[Choice[0]];
            Player->Refits.Add(Refit.Key);
            Player->ApplyConfig();
            Reward = FString::Printf(TEXT("Refit installed: %s, %s."), Refit.Name, Refit.Effect);
        }
    }
    if (Player)
    {
        Player->CurrentHull = FMath::Min(Player->MaxHull, Player->CurrentHull + Player->MaxHull*.35f);
        Player->CurrentShield = Player->MaxShield;
    }
    const int32 Room = FleetLimit - CountFleet();
    if (EndlessWave % 3 == 0 && Room > 0)
    {
        TArray<const TCHAR*> Help = {TEXT("sickle"), TEXT("talon"), TEXT("nautilus"), TEXT("sickle")};
        if (EndlessWave >= 6) Help.Insert(TEXT("manta"), 0);
        if (EndlessWave >= 9) Help.Insert(TEXT("calyx"), 0);
        if (Help.Num() > Room) Help.SetNum(Room);
        WarpGroup(EShipFaction::Katuri, Help, ObjectiveCentre().GetClampedToMaxSize2D(60000.) - FVector(14000, 0, 0), FVector::ZeroVector);
        Story(TEXT("Help"), .4f);
    }
    if (!bSelfReviewMode) UBattleAudio::PlayLocal(GetWorld(), TEXT("Recharge"), .4f);
    Announce(FString::Printf(TEXT("WAVE %d CLEARED   +%d"), EndlessWave, Bonus), Reward);
}

const UEndlessRecord* AMissionOneDirector::GetEndlessRecord()
{
    if (EndlessRecord) return EndlessRecord;
    const FString Slot = FleetSlotPrefix + TEXT("Endless");
    if (SafeSave::Exists(Slot)) EndlessRecord = Cast<UEndlessRecord>(SafeSave::Read(Slot));
    if (!EndlessRecord) EndlessRecord = NewObject<UEndlessRecord>(this);
    return EndlessRecord;
}

// The simulation ends with the pilot's ship. Keeps the five best runs.
void AMissionOneDirector::EndEndless()
{
    GetEndlessRecord();
    TArray<FEndlessRun>& Runs = EndlessRecord->Runs;
    FEndlessRun Run;
    Run.Score = Score;
    Run.Wave = EndlessWave;
    Run.Difficulty = FSpaceGameConfig::DifficultyName(FSpaceGameConfig::GetSelectedDifficulty());
    int32 Place = 0;
    while (Runs.IsValidIndex(Place) && Runs[Place].Score >= Score) ++Place;
    Runs.Insert(Run, Place);
    if (Runs.Num() > UEndlessRecord::Kept) Runs.SetNum(UEndlessRecord::Kept);
    EndlessPlace = Place < UEndlessRecord::Kept ? Place : INDEX_NONE;
    if ((!bSelfReviewMode || ReviewSuite == TEXT("flight")) &&
        !SafeSave::Write(EndlessRecord, FleetSlotPrefix + TEXT("Endless")))
        UE_LOG(LogTemp, Warning, TEXT("Could not save the endless score table."));
    EnterEndPhase(EMissionPhase::Defeat, FString::Printf(TEXT("THE LONG NIGHT  —  WAVE %d"), EndlessWave),
        EndlessPlace == 0 ? FString(TEXT("A new best run.")) : EndlessPlace > 0 ?
        FString::Printf(TEXT("Number %d in your score table."), EndlessPlace + 1) : FString(TEXT("The simulation is over.")));
    MissionGrade = EndlessWave >= 15 ? TEXT("S") : EndlessWave >= 10 ? TEXT("A") : EndlessWave >= 6 ? TEXT("B") : TEXT("C");
}
