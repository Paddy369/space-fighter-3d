// The optional goal of each mission from M1 to M12. Later missions set theirs in LateMissions.cpp.
#include "MissionOneDirector.h"

#include "AIShip.h"

namespace
{
    enum class EBonus : uint8
    {
        Losses,   // Lose at most Limit warships.
        Supplies, // Lose at most Limit transports.
        Stations, // Lose no allied station.
        Kills,    // The pilot destroys Limit ships of one class, or of any.
        Time      // Win within Limit seconds.
    };
    struct FBonus { const TCHAR* Text; EBonus Kind; int32 Limit; const TCHAR* Ship; };
    const FBonus Bonuses[] = {
        {TEXT("Lose no more than one defender"), EBonus::Losses, 1, nullptr},
        {TEXT("Lose no more than two ships"), EBonus::Losses, 2, nullptr},
        {TEXT("Clear the sector quickly"), EBonus::Time, 80, nullptr},
        {TEXT("Destroy Atlases yourself"), EBonus::Kills, 5, TEXT("atlas")},
        {TEXT("Destroy Twinbooms yourself"), EBonus::Kills, 3, TEXT("twinboom")},
        {TEXT("Keep both Citadels alive"), EBonus::Stations, 0, nullptr},
        {TEXT("Lose no more than one supply ship"), EBonus::Supplies, 1, nullptr},
        {TEXT("Destroy Havens yourself"), EBonus::Kills, 2, TEXT("haven")},
        {TEXT("Take Mars quickly"), EBonus::Time, 75, nullptr},
        {TEXT("Destroy Twinbooms yourself"), EBonus::Kills, 4, TEXT("twinboom")},
        {TEXT("Destroy warships yourself"), EBonus::Kills, 15, nullptr},
        {TEXT("Break both fortresses quickly"), EBonus::Time, 135, nullptr},
    };
    const FName Id(TEXT("bonus"));

    const FBonus* BonusFor(int32 Mission)
    {
        return Mission >= 1 && Mission <= int32(UE_ARRAY_COUNT(Bonuses)) ? &Bonuses[Mission - 1] : nullptr;
    }
}

void AMissionOneDirector::AddBonusGoal()
{
    const FBonus* Bonus = BonusFor(CurrentMission);
    if (!Bonus || FindGoal(Id)) return;
    BonusLosses = 0;
    AddGoal(Id, Bonus->Text, true, Bonus->Kind == EBonus::Kills ? Bonus->Limit : 0,
            Bonus->Kind == EBonus::Time ? float(Bonus->Limit) : -1.f);
}

void AMissionOneDirector::UpdateBonusGoal(float Dt)
{
    FMissionGoal* Goal = BonusFor(CurrentMission) ? FindGoal(Id) : nullptr;
    if (!Goal || Goal->State != EGoalState::Active || Goal->TimeLeft < 0.f) return;
    Goal->TimeLeft = FMath::Max(0.f, Goal->TimeLeft - Dt);
    if (Goal->TimeLeft <= 0.f) ResolveGoal(Id, false);
}

void AMissionOneDirector::ScoreBonusKill(const AAIShip* Ship, bool bPilot)
{
    const FBonus* Bonus = BonusFor(CurrentMission);
    FMissionGoal* Goal = Bonus ? FindGoal(Id) : nullptr;
    if (!Goal || Goal->State != EGoalState::Active) return;
    if (Ship->Faction == EShipFaction::Terran)
    {
        if (Bonus->Kind != EBonus::Kills || !bPilot || (Bonus->Ship && Ship->ShipKey != Bonus->Ship)) return;
        if (++Goal->Count >= Goal->Needed) ResolveGoal(Id, true);
        return;
    }
    const bool bCounts = Bonus->Kind == EBonus::Stations ? Ship->IsStationary() : Bonus->Kind == EBonus::Supplies ? Ship->bIsTransport :
        Bonus->Kind == EBonus::Losses && !Ship->IsStationary() && !Ship->bIsTransport && !Ship->bIsCarrierCraft;
    if (bCounts && ++BonusLosses > Bonus->Limit) ResolveGoal(Id, false);
}

// Limits that held until the victory are met.
bool AMissionOneDirector::CloseBonusGoal(bool bVictory)
{
    const FBonus* Bonus = BonusFor(CurrentMission);
    FMissionGoal* Goal = Bonus ? FindGoal(Id) : nullptr;
    if (!Goal) return false;
    // A miss stays quiet here, so that no alarm sounds over the end screen.
    if (bVictory && Bonus->Kind != EBonus::Kills) ResolveGoal(Id, true);
    else if (Goal->State == EGoalState::Active) Goal->State = EGoalState::Failed;
    return Goal->State == EGoalState::Done;
}
