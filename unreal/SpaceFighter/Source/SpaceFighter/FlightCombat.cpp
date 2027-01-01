#include "FlightCombat.h"

#include "BattleAudio.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "FighterProjectile.h"
#include "SpaceEffectActor.h"

void FlightCombat::FireTwinLaser(UStaticMeshComponent& Hull, FVector Aim, float Damage, bool bPilot)
{
    UWorld* World = Hull.GetWorld();
    AActor* Owner = Hull.GetOwner();
    const FVector Forward = Owner->GetActorForwardVector().GetSafeNormal2D();
    const FLinearColor Red(1.f, .038f, .012f);
    FActorSpawnParameters Params;
    Params.Owner = Owner;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

    // Keep the flares attached to the banked model. The two independent
    // sweeps share a convergence point on the gameplay plane.
    for (FName Arm : {FName(TEXT("Weapon_Arm_L")), FName(TEXT("Weapon_Arm_R"))})
    {
        if (!ensure(Hull.DoesSocketExist(Arm))) continue;
        const FVector Tip = Hull.GetSocketLocation(Arm);
        FVector Dir = (Aim - Tip).GetSafeNormal2D();
        if (FVector::DotProduct(Dir, Forward) < .7) Dir = Forward;
        ASpaceEffectActor::SpawnMuzzleFlash(World, Tip, Dir, Red, 1.65f);
        const FVector Start(Tip.X, Tip.Y, 0);
        if (auto* Shot = World->SpawnActor<AFighterProjectile>(Start, Dir.Rotation(), Params))
        {
            Shot->InitProjectile(Owner, Dir * TwinLaserSpeed, Red, EShipFaction::Terran,
                                 Damage, 1.25f, EShotStyle::TwinLaser);
            Shot->ConfigureRound(EFlightRound::Plasma, nullptr);
        }
    }
    if (bPilot) UBattleAudio::PlayLocal(World, TEXT("TwinLaser"), .40f);
    else UBattleAudio::Play(World, TEXT("TwinLaser"), Owner->GetActorLocation(), .32f);
}
