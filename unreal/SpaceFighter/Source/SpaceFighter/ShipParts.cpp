// Gun batteries, drives and launch bays that break one by one on a large hull.
#include "AIShip.h"

#include "BattleAudio.h"
#include "BattleVFX.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameConfig.h"
#include "MissionOneDirector.h"
#include "SpaceEffectActor.h"

void AAIShip::BuildParts()
{
    Parts.Reset();
    Scars = 0;
    const bool bLarge = Spec.Role == EAITacticalRole::CapitalLine || Spec.Role == EAITacticalRole::Carrier ||
        Spec.Role == EAITacticalRole::Station || ShipLengthCm > 4000.f;
    if (!bLarge || bIsTransport) return;
    const float Scale = FMath::Max(.01f, HullMesh->GetRelativeScale3D().X);
    for (const FName Socket : DamageSockets)
    {
        const FString Label = Socket.ToString();
        const EShipPart Kind = Label.StartsWith(TEXT("Engine_")) ? EShipPart::Drive : Label.StartsWith(TEXT("Bay_")) ? EShipPart::Bay : EShipPart::Gun;
        if (Kind == EShipPart::Drive && IsStationary()) continue;
        const FVector Local = HullMesh->GetSocketTransform(Socket, RTS_Component).GetLocation();
        // Nozzles on one side count as one drive.
        FShipPart* Group = Kind != EShipPart::Drive ? nullptr : Parts.FindByPredicate([&](const FShipPart& Part)
        {
            return Part.Kind == Kind && FMath::Sign(FMath::RoundToInt(Part.Local.Y)) == FMath::Sign(FMath::RoundToInt(Local.Y)) &&
                FVector::Dist2D(Part.Local, Local) * Scale < ShipLengthCm * .3f;
        });
        if (Group)
        {
            Group->Local = (Group->Local * Group->Sockets.Num() + Local) / (Group->Sockets.Num() + 1);
            Group->Sockets.Add(Socket);
        }
        else Parts.Add({Kind, {Socket}, Local});
    }
}

FVector AAIShip::PartLocation(const FShipPart& Part) const
{
    return HullMesh->GetComponentTransform().TransformPosition(Part.Local);
}

void AAIShip::DamagePart(const FVector& Where, float Damage, bool bPilot)
{
    const auto& Cfg = FSpaceGameConfig::Get();
    if (Cfg.PartHealth <= 0.f || bCutsceneShip) return;
    FShipPart* Nearest = nullptr;
    double Best = ShipLengthCm * .18f;
    for (FShipPart& Part : Parts)
    {
        const double Gap = FVector::Dist2D(PartLocation(Part), Where);
        if (Part.Health > 0.f && Gap < Best) { Best = Gap; Nearest = &Part; }
    }
    if (!Nearest) return;
    const float Toughness = Nearest->Kind == EShipPart::Gun ? 1.f : 1.5f;
    Nearest->Health -= Damage / (MaxHull * Cfg.PartHealth * Toughness) * (bPilot ? 1.f : Cfg.PartFleetDamage);
    if (Nearest->Health <= 0.f) BreakPart(*Nearest, bPilot);
}

void AAIShip::BreakPart(FShipPart& Part, bool bPilot)
{
    Part.Health = 0.f;
    auto* FX = GetWorld()->GetSubsystem<UBattleVFX>();
    for (const FName Socket : Part.Sockets)
    {
        WeaponSockets.Remove(Socket);
        BaySockets.Remove(Socket);
        if (Part.Kind == EShipPart::Drive && FX) FX->CutEngine(HullMesh, Socket);
    }
    NextWeaponIndex = NextBayIndex = 0;
    const FVector Where = PartLocation(Part);
    ASpaceEffectActor::SpawnExplosion(GetWorld(), Where, FMath::Clamp(ShipLengthCm / 4200.f, 1.1f, 2.1f));
    ASpaceEffectActor::SpawnWreckage(GetWorld(), Where, Velocity, Faction, ShipLengthCm * .22f);
    // The hull shader burns the latest four wounds into the paint.
    const float Size = HullMesh->GetStaticMesh() ? HullMesh->GetStaticMesh()->GetBoundingBox().GetExtent().X * .13f : 300.f;
    HullMesh->SetCustomPrimitiveDataVector4f(8 + 4 * (Scars++ % 4), FVector4f(FVector3f(Part.Local), Size));
    CurrentHull = FMath::Max(0.f, CurrentHull - MaxHull * FSpaceGameConfig::Get().PartBreakDamage);
    if (TActorIterator<AMissionOneDirector> It(GetWorld()); It) It->NotifyPartBroken(this, Part, bPilot);
}

void AAIShip::TickParts(float Dt)
{
    if (!Scars || (PartFlameTimer -= Dt) > 0.f) return;
    PartFlameTimer = FMath::FRandRange(.10f, .20f);
    auto* FX = GetWorld()->GetSubsystem<UBattleVFX>();
    for (const FShipPart& Part : Parts)
    {
        if (Part.Health > 0.f || FMath::FRand() < .35f) continue;
        const FVector Where = PartLocation(Part) + FMath::VRand() * ShipLengthCm * .018f;
        if (FMath::FRand() < .16f) ASpaceEffectActor::SpawnSecondary(GetWorld(), Where, FMath::FRandRange(.35f, .7f));
        else if (FX) FX->BeamSparks(Where, (GetActorUpVector() - GetActorForwardVector() * .6f).GetSafeNormal());
    }
}

float AAIShip::PartsLeft(EShipPart Kind) const
{
    int32 All = 0, Left = 0;
    for (const FShipPart& Part : Parts)
        if (Part.Kind == Kind) { ++All; Left += Part.Health > 0.f; }
    return All ? float(Left) / All : 1.f;
}
