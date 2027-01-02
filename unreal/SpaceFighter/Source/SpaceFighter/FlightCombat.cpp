#include "FlightCombat.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "FighterProjectile.h"
#include "GameConfig.h"

float FlightCombat::GetPilotAltitude() { return FSpaceGameConfig::Get().PilotAltitude; }
float FlightCombat::GetPilotClimbRate() { return FSpaceGameConfig::Get().PilotClimbRate; }
bool FlightCombat::GetAutoReturnToPlane() { return FSpaceGameConfig::Get().bAutoReturnToPlane; }
float FlightCombat::GetFormationAltitude() { return FSpaceGameConfig::Get().FormationAltitude; }
float FlightCombat::GetTwinLaserDuration() { return FSpaceGameConfig::Get().TwinLaserDuration; }
float FlightCombat::GetTwinLaserCycle() { return FSpaceGameConfig::Get().TwinLaserDuration + FSpaceGameConfig::Get().TwinLaserCooldown; }
float FlightCombat::GetTwinLaserRange() { return FSpaceGameConfig::Get().TwinLaserRange; }

void FlightCombat::FireTwinLaser(UStaticMeshComponent& Hull, FVector Aim, float Damage, bool bPilot)
{
    UWorld* World = Hull.GetWorld();
    AActor* Owner = Hull.GetOwner();
    const FVector Forward = Owner->GetActorForwardVector().GetSafeNormal2D();
    FLinearColor Hue(1.f, .038f, .012f);
    if (const AAIShip* Ship = Cast<AAIShip>(Owner))
    {
        if (Ship->Faction == EShipFaction::Syrrith) Hue = FLinearColor(.06f, 1.f, .02f);
        if (Ship->Faction == EShipFaction::Ozuun) Hue = FLinearColor(.40f, .03f, 1.f);
    }
    FActorSpawnParameters Params;
    Params.Owner = Owner;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

    // Both arms lock their firing angle for the burn and sweep with the ship.
    bool bSoundStarted = false;
    for (FName Arm : {FName(TEXT("Weapon_Arm_L")), FName(TEXT("Weapon_Arm_R"))})
    {
        if (!ensure(Hull.DoesSocketExist(Arm))) continue;
        const FVector Tip = Hull.GetSocketLocation(Arm);
        FVector Dir = (Aim - Owner->GetActorLocation()).GetSafeNormal();
        if (FVector::DotProduct(Dir.GetSafeNormal2D(), Forward) < .7) Dir = Forward;
        // Narrow the gap without crossing the two strings before the target.
        const FVector Offset = Tip - Owner->GetActorLocation();
        const FVector Lateral = Offset - Forward * FVector::DotProduct(Offset,Forward);
        const double Distance = FMath::Max(4000.,FVector::Distance(Aim,Owner->GetActorLocation()));
        Dir = (Dir * Distance - Lateral * .72).GetSafeNormal();
        if (auto* Beam = World->SpawnActor<AFighterProjectile>(Tip, Dir.Rotation(), Params))
        {
            Beam->InitTwinBeam(Hull, Arm, Dir, Hue, Damage);
            if (!bSoundStarted)
            {
                Beam->SetBeamAudio(UBattleAudio::PlayTwinBeam(Beam->GetRootComponent(), bPilot));
                bSoundStarted = true;
            }
        }
    }
}
