#include "FleetCommand.h"
#include "AIShip.h"
#include "CombatRegistry.h"
#include "Comms.h"
#include "FighterPawn.h"
#include "GameConfig.h"
#include "Kismet/GameplayStatics.h"

namespace
{
    constexpr float PlanStep = .4f;
    constexpr float FormTimeout = 10.f;

    bool IsAlive(const AActor* Actor)
    {
        if (const auto* Ship = Cast<AAIShip>(Actor)) return !Ship->bDestroyed && !Ship->bEscaped && !Ship->bArriving && !Ship->bCutsceneShip;
        if (const auto* Pilot = Cast<AFighterPawn>(Actor)) return !Pilot->bDestroyed && !Pilot->IsInCutscene();
        return false;
    }
}

bool UFleetCommandSubsystem::CanJoin(const AAIShip* Ship)
{
    using Role = EAITacticalRole;
    return Ship && IsAlive(Ship) && Ship->IsActorTickEnabled() && Ship->Behavior == EAIBehavior::Combat &&
        Ship->Order != ECarrierOrder::EscortCarrier && Ship->LaunchClearTimer <= 0 && Ship->Elite != EElite::Duelist && Ship->Spec.WeaponDamage > 0 &&
        (Ship->Spec.Role == Role::Interceptor || Ship->Spec.Role == Role::StrikeFighter || Ship->Spec.Role == Role::Bomber);
}

FVector UFleetCommandSubsystem::Centre(const FAttackWing& Wing)
{
    FVector Sum = FVector::ZeroVector;
    for (const auto& Ship : Wing.Ships) Sum += Ship->GetActorLocation();
    Sum /= FMath::Max(1, Wing.Ships.Num());
    Sum.Z = 0;
    return Sum;
}

int32 UFleetCommandSubsystem::CountCommandable() const
{
    const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
    int32 Count = 0;
    for (const auto& Wing : Katuri)
    {
        int32 Live = 0;
        FVector Sum = FVector::ZeroVector;
        for (const auto& Ship : Wing.Ships)
            if (CanJoin(Ship.Get())) { ++Live; Sum += Ship->GetActorLocation(); }
        if (Live && Pilot && (Wing.bOrdered || FVector::Dist2D(Sum/Live, Pilot->GetActorLocation()) < CommandRange)) Count += Live;
    }
    return Count;
}

void UFleetCommandSubsystem::ClearOrder()
{
    Order = EWingOrder::Free;
    OrderTarget.Reset();
    for (auto& Wing : Katuri)
    {
        Wing.bOrdered = false;
        Wing.TargetAge = 99.f; // Look for a target of their own at once.
        for (const auto& Ship : Wing.Ships)
            if (Ship.IsValid()) Ship->bWingRecalled = Ship->bWingOrdered = false;
    }
}

int32 UFleetCommandSubsystem::GiveOrder(EWingOrder NewOrder)
{
    const auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
    if (!Pilot || (NewOrder == EWingOrder::Attack && !IsAlive(Pilot->GetLockedTarget()))) return 0;
    const int32 Ready = CountCommandable();
    if (!Ready) return 0;
    ClearOrder();
    PlanTimer = PlanStep;
    if (NewOrder == EWingOrder::Free) return Ready;
    for (auto& Wing : Katuri)
    {
        Wing.Ships.RemoveAll([](const auto& Ship){ return !Ship.IsValid(); });
        Wing.bOrdered = Wing.Ships.Num() && FVector::Dist2D(Centre(Wing), Pilot->GetActorLocation()) < CommandRange;
    }
    Order = NewOrder;
    OrderTarget = NewOrder == EWingOrder::Attack ? Pilot->GetLockedTarget() : nullptr;
    return Ready;
}

// Covering wings go for whoever hunts the pilot, then for anyone close by.
AActor* UFleetCommandSubsystem::OrderedTarget() const
{
    if (Order == EWingOrder::Attack) return OrderTarget.Get();
    const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0);
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (Order != EWingOrder::Cover || !Pilot || !Registry) return nullptr;
    AActor* Best = nullptr;
    double Score = 30000.;
    for (const auto& Ref : Registry->GetFactionShips(EShipFaction::Terran))
    {
        if (!Ref.IsValid() || !IsAlive(Ref.Get())) continue;
        const double Gap = FVector::Dist2D(Ref->GetActorLocation(), Pilot->GetActorLocation()) * (Ref->GetCombatTarget() == Pilot ? .5 : 1.);
        if (Gap < Score) { Score = Gap; Best = Ref.Get(); }
    }
    return Best;
}

void UFleetCommandSubsystem::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    if ((PlanTimer += DeltaTime) < PlanStep) return;
    PilotBudget = FSpaceGameConfig::Get().PilotAttackerBudget;
    PilotPressure = 0;
    if (const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld()))
        for (const auto& Ship : Registry->GetFactionShips(EShipFaction::Terran))
            if (Ship.IsValid() && IsAlive(Ship.Get()) && Cast<AFighterPawn>(Ship->GetCombatTarget()))
                PilotPressure += Ship->GetShipLengthCm() > 3000 || Ship->IsStationary() ? 3 : 1;
    if (Order == EWingOrder::Attack && !IsAlive(OrderTarget.Get()))
    {
        ClearOrder();
        UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_OrderDone")}, 0.f);
    }
    Plan(EShipFaction::Katuri, Katuri, PlanTimer);
    if (Order != EWingOrder::Free && !Katuri.ContainsByPredicate([](const auto& Wing){ return Wing.bOrdered; })) ClearOrder();
    Plan(EShipFaction::Terran, Terran, PlanTimer);
    PlanTimer = 0.f;
}

// Lower is better. Prefer near, weakened and isolated ships, and anyone hurting our capitals.
AActor* UFleetCommandSubsystem::ChooseTarget(EShipFaction Faction, const FAttackWing& Wing, const TArray<FAttackWing>& Wings) const
{
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Registry) return nullptr;
    const FVector Here = Centre(Wing);
    const bool bBombers = Wing.Ships.ContainsByPredicate([](const auto& Ship){ return Ship->Spec.Role == EAITacticalRole::Bomber; });
    auto Crowd = [&](const AActor* Target)
    {
        int32 Count = 0;
        for (const auto& Other : Wings) Count += &Other != &Wing && Other.Target.Get() == Target;
        return Count;
    };
    AActor* Best = nullptr;
    float BestScore = TNumericLimits<float>::Max();
    auto Offer = [&](AActor* Target, float Score)
    {
        if (Target == Wing.Target.Get()) Score *= .75f;
        if (Score < BestScore) { BestScore = Score; Best = Target; }
    };
    const auto& Enemies = Registry->GetFactionShips(Faction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri);
    for (const auto& Ref : Enemies)
    {
        AAIShip* Ship = Ref.Get();
        if (!Ship || !IsAlive(Ship)) continue;
        const bool bLarge = Ship->GetShipLengthCm() > 4000 || Ship->IsStationary() || Ship->bIsCarrier;
        float Score = FVector::Dist2D(Here, Ship->GetActorLocation()) + 6000.f;
        Score *= bLarge ? (bBombers ? .7f : 1.2f) : 1.f;
        if (Ship->CurrentShield <= 0) Score *= .8f;
        if (Ship->IncomingDamageMultiplier < .4f) Score *= 3.f;
        if (Ship->bIsTransport) Score *= .7f;
        if (Ship->Elite == EElite::Warden && Ship->CurrentShield > 0) Score *= .7f; // Break the cover first.
        if (Ship->CurrentHull < Ship->MaxHull*.5f) Score *= .8f;
        if (const auto* Victim = Cast<AAIShip>(Ship->GetCombatTarget()))
            if (Victim->bIsCarrier || Victim->bIsAlliedObjective || Victim->bIsTransport || Victim->GetShipLengthCm() > 4000) Score *= .75f;
        int32 Cover = 0;
        for (const auto& Friend : Enemies)
            Cover += Friend.IsValid() && Friend != Ref && IsAlive(Friend.Get()) &&
                FVector::DistSquared2D(Friend->GetActorLocation(), Ship->GetActorLocation()) < FMath::Square(12000.);
        Score *= 1.f + .05f*FMath::Min(Cover, 6);
        Score *= 1.f + (bLarge ? .15f : .7f)*Crowd(Ship);
        Offer(Ship, Score);
    }
    if (Faction == EShipFaction::Terran)
        if (auto* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)); Pilot && IsAlive(Pilot))
            Offer(Pilot, (FVector::Dist2D(Here, Pilot->GetActorLocation()) + 6000.f) * .85f * (1.f + .6f*Crowd(Pilot)) *
                ((Wing.Target.Get() == Pilot ? IsPilotSwarmed() : IsPilotCrowded()) ? 4.f : 1.f));
    return Best;
}

void UFleetCommandSubsystem::Plan(EShipFaction Faction, TArray<FAttackWing>& Wings, float Step)
{
    const auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Registry) return;

    TSet<const AAIShip*> Placed;
    for (auto& Wing : Wings)
    {
        Wing.Ships.RemoveAll([](const auto& Ship)
        {
            if (CanJoin(Ship.Get())) return false;
            if (Ship.IsValid()) { Ship->WingTarget.Reset(); Ship->bWingForming = Ship->bWingRecalled = Ship->bWingOrdered = false; Ship->WingPace = 1.f; }
            return true;
        });
        for (const auto& Ship : Wing.Ships) Placed.Add(Ship.Get());
    }
    Wings.RemoveAll([](const FAttackWing& Wing){ return Wing.Ships.IsEmpty(); });

    // New arrivals join a wing nearby. Attack wings only take on ships that can keep up.
    for (const auto& Ref : Registry->GetFactionShips(Faction))
    {
        if (!CanJoin(Ref.Get()) || Placed.Contains(Ref.Get())) continue;
        FAttackWing* Best = nullptr;
        double Range = TNumericLimits<double>::Max();
        for (auto& Wing : Wings)
        {
            const double D = FVector::Dist2D(Centre(Wing), Ref->GetActorLocation());
            if (Wing.Ships.Num() < WingSize && D < (Wing.bForming ? 35000. : 15000.) && D < Range) { Best = &Wing; Range = D; }
        }
        if (!Best) Best = &Wings.AddDefaulted_GetRef();
        Best->Ships.Add(Ref);
    }

    // Survivors of a broken wing join another instead of fighting on alone.
    for (int32 I = Wings.Num() - 1; I >= 0; --I)
    {
        if (Wings[I].Ships.Num() > 2) continue;
        for (int32 J = 0; J < Wings.Num(); ++J)
        {
            if (I == J || Wings[I].bOrdered != Wings[J].bOrdered || Wings[I].Ships.Num() + Wings[J].Ships.Num() > WingSize ||
                FVector::Dist2D(Centre(Wings[I]), Centre(Wings[J])) > 30000) continue;
            Wings[J].Ships.Append(Wings[I].Ships);
            Wings.RemoveAt(I);
            break;
        }
    }

    static constexpr float Flank[WingSize] = {0.f, -32.f, 32.f, -55.f, 55.f};
    static constexpr float Across[WingSize] = {0.f, -2400.f, 2400.f, -4800.f, 4800.f};
    for (auto& Wing : Wings)
    {
        Wing.StateAge += Step;
        Wing.TargetAge += Step;
        if (Wing.bOrdered) Wing.Target = OrderedTarget();
        else if (!IsAlive(Wing.Target.Get()) || Wing.TargetAge > 4.f)
        {
            Wing.Target = ChooseTarget(Faction, Wing, Wings);
            Wing.TargetAge = 0.f;
        }
        const FVector Middle = Centre(Wing);
        const AActor* Target = Wing.Target.Get();
        const FVector Ahead = Target ? (Target->GetActorLocation() - Middle).GetSafeNormal2D() : FVector::ForwardVector;
        const double Distance = Target ? FVector::Dist2D(Target->GetActorLocation(), Middle) : 0.;
        double Spread = 0., Farthest = 0., Nearest = TNumericLimits<double>::Max();
        bool bPressed = !Target;
        for (const auto& Ship : Wing.Ships)
        {
            Spread = FMath::Max(Spread, FVector::Dist2D(Ship->GetActorLocation(), Middle));
            const double Gap = Target ? FVector::Dist2D(Ship->GetActorLocation(), Target->GetActorLocation()) : 0.;
            Farthest = FMath::Max(Farthest, Gap);
            Nearest = FMath::Min(Nearest, Gap);
            bPressed |= Ship->TimeSinceHit < 1.f;
        }
        const bool bWasForming = Wing.bForming;
        if (Wing.bForming) Wing.bForming = !bPressed && Wing.StateAge < FormTimeout && (Wing.Ships.Num() < 3 || Farthest - Nearest > 4500.);
        else Wing.bForming = !bPressed && Distance > 45000. && Spread > 14000. && Wing.StateAge > 6.f;
        if (bWasForming != Wing.bForming) Wing.StateAge = 0.f;

        for (int32 I = 0; I < Wing.Ships.Num(); ++I)
        {
            AAIShip& Ship = *Wing.Ships[I];
            Ship.WingTarget = Wing.Target;
            Ship.bWingOrdered = Wing.bOrdered;
            Ship.bWingRecalled = Wing.bOrdered && !Wing.Target.IsValid();
            Ship.bWingForming = Wing.bForming && !Wing.bOrdered;
            Ship.WingPoint = Middle + Ahead*6000. + FVector(-Ahead.Y, Ahead.X, 0)*Across[I];
            if (Ship.bWingRecalled)
                if (const AActor* Pilot = UGameplayStatics::GetPlayerPawn(GetWorld(), 0))
                {
                    // Rows of five in an arrowhead behind the pilot.
                    const int32 Row = int32(&Wing - Wings.GetData());
                    Ship.WingPoint = FVector(-3600.*(Row + 1) - 900.*((I + 1)/2), (I % 2 ? -1. : 1.)*2600.*((I + 1)/2), 0);
                }
            // The front eases off on the way in, so everyone reaches firing range together.
            const double Lead = Target ? Farthest - FVector::Dist2D(Ship.GetActorLocation(), Target->GetActorLocation()) : 0.;
            Ship.WingPace = bPressed ? 1.f : FMath::Clamp(1.f - float(Lead)/7000.f, .35f, 1.f);
            // Close in from several bearings, so a target cannot face them all.
            Ship.FlankAngle = Flank[I];
            if (I) Ship.OrbitDir = I % 2 ? -1.f : 1.f;
        }
    }
}
