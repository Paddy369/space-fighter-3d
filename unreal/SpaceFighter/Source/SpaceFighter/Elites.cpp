// Hostile elites from M6 on. A Warden shelters the ships around it until its own shield breaks.
// A Duelist leaves its wing and hunts the pilot with attack runs like those of Lieutenant Rook.
#include "MissionOneDirector.h"

#include "AIShip.h"
#include "CombatRegistry.h"
#include "Comms.h"
#include "Engine/DamageEvents.h"
#include "MissionMenu.h"

namespace
{
    constexpr float ShelterReach = 13000.f, CheckStep = .25f, Rest = 9.f;
    constexpr int32 Points = 400;

    EElite KindFor(FName Key)
    {
        if (Key == TEXT("bulwark") || Key == TEXT("halberd") || Key == TEXT("lancer") ||
            Key == TEXT("willow") || Key == TEXT("yew") || Key == TEXT("obsidian") || Key == TEXT("basalt") || Key == TEXT("obelisk")) return EElite::Warden;
        if (Key == TEXT("corsair") || Key == TEXT("hornet") || Key == TEXT("thistle") || Key == TEXT("beryl") || Key == TEXT("halo")) return EElite::Duelist;
        return EElite::None;
    }
}

void AAIShip::MakeElite(EElite Kind)
{
    Elite = Kind;
    const bool bWarden = Kind == EElite::Warden;
    MaxShield = CurrentShield = MaxShield * (bWarden ? 1.5f : 1.8f);
    MaxHull = CurrentHull = MaxHull * (bWarden ? 1.f : 1.4f);
    if (!bWarden) { Spec.MaxSpeed *= 1.15f; Spec.TurnRateDeg *= 1.35f; }
    DisplayName = EliteName();
}

const TCHAR* AAIShip::EliteName() const
{
    return Elite == EElite::Warden ? TEXT("Warden") : Elite == EElite::Duelist ? TEXT("Duelist") : TEXT("");
}

void AMissionOneDirector::UpdateElites(float Dt)
{
    for (float& Left : EliteRest) Left -= Dt;
    if ((EliteClock += Dt) < CheckStep) return;
    EliteClock = 0.f;
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Registry) return;
    const auto& Ships = Registry->GetEnemies(EShipFaction::Katuri);
    const bool bEndless = CurrentMission == MissionMenu::Endless;
    const bool bAllowed = bEndless ? EndlessWave >= 3 : CurrentMission >= 6;
    const int32 Most[] = {0, 1, CurrentMission >= 11 ? 2 : 1}; // Alive at once, by kind.
    int32 Alive[] = {0, 0, 0};
    for (const auto& Ref : Ships)
        if (Ref.IsValid() && !Ref->bDestroyed) ++Alive[int32(Ref->Elite)];

    for (const auto& Ref : Ships)
    {
        AAIShip* Ship = Ref.Get();
        if (!Ship || Ship->bDestroyed || Ship->bArriving || Ship->bCutsceneShip) continue;
        if (Ship->Elite == EElite::Warden && Ship->CurrentShield > 0.f)
            for (const auto& Other : Ships)
                if (Other.IsValid() && Other->Faction == Ship->Faction && Other->Elite != EElite::Warden && !Other->bAce && !Other->IsStationary() && !Other->bIsCarrier &&
                    FVector::DistSquared2D(Other->GetActorLocation(), Ship->GetActorLocation()) < FMath::Square(ShelterReach))
                {
                    Other->ShelterTime = CheckStep * 1.6f;
                    Other->Shelter = Ship;
                }
        if (Ship->bEliteAsked) continue;
        const EElite Kind = KindFor(Ship->ShipKey);
        Ship->bEliteAsked = true; // Every ship is considered once, as it arrives.
        if (!bAllowed || Kind == EElite::None || EliteRest[int32(Kind)] > 0.f || Ship->bAce || Ship->bIsCarrierCraft || Ship->Behavior != EAIBehavior::Combat ||
            Alive[int32(Kind)] >= Most[int32(Kind)] || FMath::FRand() > .6f) continue;
        Ship->MakeElite(Kind);
        if (Kind == EElite::Warden) UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Warden")}, 300.f);
        else UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Duelist")}, 240.f);
        ++Alive[int32(Kind)];
        EliteRest[int32(Kind)] = Rest;
        UE_LOG(LogTemp, Display, TEXT("Elite %s %s joined M%d at %.0fs"), Ship->EliteName(), *Ship->ShipKey.ToString(), CurrentMission, MissionElapsedSec);
    }
}

// An elite shot down by the pilot pays extra and always drops a pickup.
void AMissionOneDirector::RewardElite(const AAIShip& Ship)
{
    Score += Points;
    KillsSinceLastDrop = 1000;
    AddFloat(Ship.GetActorLocation() + FVector(0, 0, 600), FString::Printf(TEXT("%s DOWN  +%d"), *FString(Ship.EliteName()).ToUpper(), Points), FLinearColor(1.f, .80f, .25f));
}

#if WITH_EDITOR
const TCHAR* AMissionOneDirector::CheckElites()
{
    const FVector Site(0, -560000, 0);
    AAIShip* Warden = SpawnFleetShip(TEXT("bulwark"), EShipFaction::Terran, Site, FRotator::ZeroRotator, false);
    AAIShip* Near = SpawnFleetShip(TEXT("anvil"), EShipFaction::Terran, Site + FVector(6000, 0, 0), FRotator::ZeroRotator, false);
    AAIShip* Far = SpawnFleetShip(TEXT("anvil"), EShipFaction::Terran, Site + FVector(40000, 0, 0), FRotator::ZeroRotator, false);
    for (AAIShip* Ship : {Warden, Near, Far}) { Ship->bArriving = false; Ship->bEliteAsked = true; }
    Warden->MakeElite(EElite::Warden);
    auto Loss = [this](AAIShip* Ship)
    {
        const float Was = Ship->CurrentShield;
        Ship->TakeDamage(20.f, FDamageEvent(), nullptr, this);
        return Was - Ship->CurrentShield;
    };
    const TCHAR* Broken = nullptr;
    UpdateElites(CheckStep);
    const float Covered = Loss(Near), Open = Loss(Far);
    if (Covered >= Open * .8f) Broken = TEXT("a Warden did not shelter its neighbour");
    Warden->CurrentShield = 0.f;
    Near->ShelterTime = 0.f;
    UpdateElites(CheckStep);
    if (Loss(Near) < Open * .99f) Broken = TEXT("a Warden without a shield still sheltered its neighbour");
    for (AAIShip* Ship : {Warden, Near, Far}) { AlliedShips.Remove(Ship); HostileShips.Remove(Ship); Ship->Destroy(); }
    return Broken;
}
#endif
