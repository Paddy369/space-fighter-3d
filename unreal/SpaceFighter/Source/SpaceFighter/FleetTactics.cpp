#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "CombatRegistry.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FlightCombat.h"
#include "GameConfig.h"
#include "Kismet/GameplayStatics.h"
#include "MissionOneDirector.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "SpaceEffectActor.h"

FVector AAIShip::BayLocation(int32 Index) const
{
    if (!BaySockets.IsEmpty()) return HullMesh->GetSocketLocation(BaySockets[Index % BaySockets.Num()]);
    // Legacy Fortress meshes have four radial launch positions but no bay sockets.
    const FVector Out = GetActorForwardVector().RotateAngleAxis(45.f + 90.f*(Index % 4), FVector::UpVector);
    return GetActorLocation() + Out * (.72 * HullHalfExtents.X);
}

// Bay-launched fighters are faster and fire more often than the same hull on patrol.
void AAIShip::MakeCarrierCraft()
{
    const auto& Cfg = FSpaceGameConfig::Get();
    bIsCarrierCraft = true;
    Spec.MaxSpeed *= Cfg.CarrierCraftSpeed;
    Spec.TurnRateDeg *= Cfg.CarrierCraftSpeed;
    if (Spec.Role != EAITacticalRole::LaserKiter) Spec.FireInterval /= Cfg.CarrierCraftFireRate;
}

void AAIShip::TickHangar(float Dt)
{
    if (!bIsCarrier || bCutsceneShip || Behavior == EAIBehavior::Retreat || CarrierLaunchRemaining <= 0) return;
    if ((CarrierLaunchTimer -= Dt) > 0 || PartsLeft(EShipPart::Bay) <= 0.f) return;
    const auto& Bay = Spec.Carrier;
    const auto& Cfg = FSpaceGameConfig::Get();
    auto* Registry = UCombatRegistrySubsystem::Get(GetWorld());
    if (!Registry) return;
    LaunchedWing.RemoveAllSwap([](const auto& Ref){ return !Ref.IsValid() || Ref->bDestroyed || Ref->bEscaped; });
    int32 Airborne = 0;
    for (const auto& Ref : Registry->GetFactionShips(Faction))
        if (Ref.IsValid() && Ref->bIsCarrierCraft && !Ref->bDestroyed && !Ref->bEscaped) ++Airborne;
    const int32 Slots = FMath::Min3(Bay.ActiveCap - LaunchedWing.Num(), Cfg.CarrierCraftCap - Airborne,
                                  Cfg.FactionShipCap - Registry->CountAliveFaction(Faction));
    if (Slots <= 0)
    {
        CarrierLaunchTimer = .45f;
        BurstLeft = 0;
        return;
    }
    if (!BurstLeft)
    {
        BurstSize = BurstLeft = FMath::Min3(Slots, CarrierLaunchRemaining, EmergencyCraft ? EmergencyCraft : Bay.Burst);
        BayPrepTimer = .70f;
        BurstLeader.Reset();
        SquadFocusTarget.Reset();
        float Best = TNumericLimits<float>::Max();
        for (const auto& Ref : Registry->GetAllShips())
        {
            if (!Ref.IsValid() || Ref->Faction == Faction || Ref->bCutsceneShip || Ref->bDestroyed || Ref->bArriving) continue;
            const float Score = FVector::Dist2D(GetActorLocation(), Ref->GetActorLocation()) *
                (Ref->bIsCarrier || Ref->ShipLengthCm > 4000 ? .55f : 1.f);
            if (Score < Best) { Best = Score; SquadFocusTarget = Ref.Get(); }
        }
        UBattleAudio::Play(GetWorld(), TEXT("CarrierLaunch"), BayLocation(NextBayIndex), .34f, .20f);
    }
    if ((BayPrepTimer -= Dt) > 0)
    {
        GlowPulse = 1.f - BayPrepTimer/.7f;
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
            for (int32 I = 0; I < FMath::Min(BurstSize, BaySockets.IsEmpty() ? 4 : BaySockets.Num()); ++I)
                FX->BayFlare(BayLocation(NextBayIndex+I), FShipCatalog::FactionAccent(Faction), GlowPulse);
        return;
    }
    TActorIterator<AMissionOneDirector> Director(GetWorld());
    if (!Director) return;
    const float Roll = FMath::FRand();
    const FName Key = EmergencyCraft ? (Roll < .5f ? Bay.Light : Bay.Medium) :
        Roll < Bay.LightChance ? Bay.Light : Roll < Bay.LightChance + Bay.MediumChance ? Bay.Medium : Bay.Heavy;
    FVector Pos = BayLocation(NextBayIndex++);
    const int32 Slot = BurstSize - BurstLeft;
    const float Side = Slot % 2 ? 1.f : -1.f;
    const double Span = FlightCombat::GetFormationAltitude();
    Pos.Z = FMath::Clamp(Pos.Z + Side * 500., -Span, Span);
    const FVector Out = (Pos - GetActorLocation()).GetSafeNormal2D();
    if (AAIShip* Craft = Director->SpawnCarrierCraft(this, Key, Pos, Out.Rotation()))
    {
        int32 Escorts = 0;
        for (const auto& Ref : LaunchedWing) Escorts += Ref->Order == ECarrierOrder::EscortCarrier;
        Craft->Order = Escorts < 1 ? ECarrierOrder::EscortCarrier : ECarrierOrder::StrikeWing;
        Craft->ParentCarrier = this;
        Craft->Velocity = Velocity + Out*1940.f;
        Craft->LaunchClearTimer = .75f;
        Craft->OrbitDir = Side;
        Craft->FlankAngle = Side * 28.f;
        if (!BurstLeader.IsValid()) BurstLeader = Craft;
        Craft->SquadLeader = BurstLeader;
        Craft->SquadId = BurstLeader->GetUniqueID();
        if (Escorts >= 1) Craft->SquadFocusTarget = SquadFocusTarget;
        LaunchedWing.Add(Craft);
        --CarrierLaunchRemaining;
        if (EmergencyCraft) --EmergencyCraft;
    }
    CarrierLaunchTimer = --BurstLeft ? Bay.Stagger : EmergencyCraft ? .5f :
        Cfg.CarrierLaunchInterval > 0 ? Cfg.CarrierLaunchInterval : Bay.Cooldown;
}

void AAIShip::CheckStationPhase()
{
    if (Spec.Role != EAITacticalRole::Station || bCutsceneShip || CurrentHull <= 0) return;
    const float Integrity = (CurrentHull + CurrentShield)/FMath::Max(1.f, MaxHull+MaxShield);
    while (StationPhase < 2 && Integrity <= (StationPhase ? .33f : .66f))
    {
        ++StationPhase;
        PhasePulse = 1.2f;
        FVector Vent = BayLocation(StationPhase);
        for (FName Socket : WeaponSockets)
            if (Socket.ToString().Contains(TEXT("Flank"))) { Vent = HullMesh->GetSocketLocation(Socket); break; }
        ASpaceEffectActor::SpawnExplosion(GetWorld(), Vent, 1.15f);
        if (StationPhase == 1 && ShipKey == "fortress")
        {
            EmergencyCraft = FMath::Min(4, CarrierLaunchRemaining);
            BurstLeft = NextBayIndex = 0;
            CarrierLaunchTimer = 0;
        }
        if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
        {
            It->StationAlert = DisplayName.ToUpper() + (StationPhase == 2 ? TEXT("  /  CORE CRITICAL") :
                EmergencyCraft ? TEXT("  /  RING BREACHED — SCRAMBLING INTERCEPTORS") : TEXT("  /  OUTER RING BREACHED"));
            It->StationAlertUntil = GetWorld()->GetTimeSeconds() + 3.f;
        }
    }
}

// Fires walk along the hull, it breaks, and only the wreck itself slows down.
void AAIShip::TickWreck(float Dt)
{
    const float Before = DyingTime;
    DyingTime += Dt;
    if (DyingTime >= DyingDuration)
    {
        Destroy();
        return;
    }
    if (Before < SnapTime && DyingTime >= SnapTime)
    {
        ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), Spec.ExplosionScale*1.05f);
        ASpaceEffectActor::SpawnWreckage(GetWorld(), GetActorLocation(), Velocity, Faction, ShipLengthCm);
        BreakHull();
    }
    const bool bBroken = DyingTime >= SnapTime;
    const float Since = DyingTime - SnapTime;
    // The moment of the break plays at a third of the speed for this vessel alone.
    const bool bLight = SnapTime <= 0.f;
    const float Pace = bLight ? 1.f : bBroken ? FMath::Lerp(.30f, 1.f, FMath::SmoothStep(.35f, 1.1f, Since)) : FMath::Lerp(1.f, .45f, DyingTime/SnapTime);
    if (!IsStationary())
    {
        AddActorWorldOffset(Velocity * Dt * .55f * Pace);
        if (!bBroken) HullMesh->AddLocalRotation(FRotator(-3*Dt, 0, 9*Dt));
    }
    if (WreckSkins[0] && bBroken)
    {
        const float T = Since/(DyingDuration-SnapTime);
        for (int32 I=0; I<2; ++I)
        {
            const float Side = I ? -1.f : 1.f;
            if (bLight)
            {
                WreckHalves[I]->AddWorldOffset(GetActorQuat().RotateVector(FVector(Side*.50f, Side*.16f, -Side*.10f)) * ShipLengthCm * Dt);
                WreckHalves[I]->AddLocalRotation(FRotator(Side*38.f, Side*(30.f + GetUniqueID()%50), Side*-95.f) * Dt);
            }
            else
            {
                WreckHalves[I]->AddLocalOffset(FVector(Side*ShipLengthCm*.17f, Side*ShipLengthCm*.03f, -Side*ShipLengthCm*.012f) * Dt * Pace);
                WreckHalves[I]->AddLocalRotation(FRotator(Side*7.f, Side*6.f, Side*-11.f) * Dt * Pace);
            }
            WreckSkins[I]->SetScalarParameterValue(TEXT("Cooling"), FMath::SmoothStep(0.f, .6f, T));
            WreckSkins[I]->SetScalarParameterValue(TEXT("Dissolve"), FMath::SmoothStep(.42f, 1.f, T));
        }
    }
    if (!bLight && (DamageSmokeTimer -= Dt) <= 0 && DyingTime < .8f*DyingDuration)
    {
        // Before the break, blasts run from one end toward the cut.
        DamageSmokeTimer = bBroken ? FMath::FRandRange(.30f, .5f) : FMath::Lerp(.26f, .10f, DyingTime/SnapTime);
        const FVector Half = HullHalfExtents;
        const float Along = bBroken ? FMath::FRandRange(-.8f, .8f) : FMath::Lerp(.85f, .05f, DyingTime/SnapTime) * (FMath::RandBool() ? 1.f : -1.f);
        const FVector Local(Half.X*Along, Half.Y*FMath::FRandRange(-.5f, .5f), Half.Z*.5f);
        ASpaceEffectActor::SpawnSecondary(GetWorld(), GetActorLocation() + GetActorQuat().RotateVector(Local),
            FMath::Clamp(ShipLengthCm/9000.f, .5f, 1.15f) * FMath::FRandRange(.7f, 1.15f));
    }
}

void AAIShip::BreakHull()
{
    auto* Skin = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_WreckHull.M_WreckHull"));
    HullMesh->SetVisibility(false, true);
    if (!Skin || !HullMesh->GetStaticMesh()) return;
    const float Cut = FMath::FRandRange(-.16f, .16f);
    for (int32 I=0; I<2; ++I)
    {
        auto* Half = NewObject<UStaticMeshComponent>(this);
        Half->SetupAttachment(RootComponent);
        Half->SetStaticMesh(HullMesh->GetStaticMesh());
        Half->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Half->SetCastShadow(false);
        auto* Paint = UMaterialInstanceDynamic::Create(Skin, this);
        for (const TCHAR* Map : {TEXT("MacroBaseColor"), TEXT("MacroORM"), TEXT("MacroNormal")})
        {
            UTexture* Texture = nullptr;
            if (const auto* Source = HullMesh->GetMaterial(0); Source && Source->GetTextureParameterValue(FName(Map), Texture) && Texture)
                Paint->SetTextureParameterValue(FName(Map), Texture);
        }
        Paint->SetScalarParameterValue(TEXT("Cut"), Cut);
        Paint->SetScalarParameterValue(TEXT("Side"), I ? -1.f : 1.f);
        for (int32 Slot=0; Slot<HullMesh->GetNumMaterials(); ++Slot) Half->SetMaterial(Slot, Paint);
        Half->RegisterComponent();
        Half->SetWorldTransform(HullMesh->GetComponentTransform());
        WreckHalves[I] = Half;
        WreckSkins[I] = Paint;
    }
}

AAIShip* AAIShip::ScreenAnchor() const
{
    AAIShip* Best = nullptr;
    float Range = 45000.f;
    if (auto* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
        for (const auto& Ref : Reg->GetFactionShips(Faction))
        {
            if (!Ref.IsValid() || Ref.Get() == this || Ref->bDestroyed || Ref->bCutsceneShip || Ref->bArriving) continue;
            if (Ref->Spec.Role != EAITacticalRole::CapitalLine &&
                !(Spec.Role == EAITacticalRole::Carrier ? Ref->Spec.Role == EAITacticalRole::EscortScreen : Ref->bIsCarrier)) continue;
            const float D = FVector::Dist2D(GetActorLocation(), Ref->GetActorLocation());
            if (D < Range) { Best = Ref.Get(); Range = D; }
        }
    return Best;
}

void AAIShip::SteerTwin(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe)
{
    using Phase = ETwinboomState;
    const FVector Goal = Target ? Target->GetActorLocation() : GetActorLocation() + GetActorForwardVector()*30000;
    const float Dist = FVector::Dist2D(GetActorLocation(), Goal);
    Heading = (Goal - GetActorLocation()).GetSafeNormal2D();
    StateTime -= Dt;
    if (TwinState == Phase::Sweeping && StateTime <= .0001f)
    {
        TwinState = Phase::PeelOffCool;
        if (FMath::RandBool()) OrbitDir *= -1;
        PeelZ = GetActorLocation().Z + (GetActorLocation().Z > 0 ? -1400 : 1400);
        StateTime += FlightCombat::GetTwinLaserCycle() - FlightCombat::GetTwinLaserDuration() - .6f;
        UBattleAudio::Play(GetWorld(), TEXT("TwinLaserCool"), GetActorLocation(), .30f);
    }
    if (TwinState == Phase::PeelOffCool && StateTime <= .0001f) TwinState = Phase::Positioning;
    if (TwinState == Phase::Positioning)
    {
        if (!Target) { Speed = 0; return; }
        TacticalHeight = Goal.Z + OrbitDir*350;
        Speed *= Dist > 41400 ? 1.f : Dist > 36000 ? .6f : Dist < 28800 ? -.6f : 0.f;
        Strafe = OrbitDir*Spec.MaxSpeed*(Dist < 28800 ? .6f : .45f);
        const float Range = FMath::Min(40200.f, Spec.WeaponRange);
        if (Dist > Range || Dist < FMath::Min(28800.f, Range*.72f) || FireCooldown > .6f ||
            FVector::DotProduct(Heading, GetActorForwardVector()) < .88f) return;
        TwinState = Phase::Charging;
        StateTime = .6f;
        LockedZ = Goal.Z;
        UBattleAudio::Play(GetWorld(), TEXT("TwinLaserCharge"), GetActorLocation(), .42f, 0.f);
    }
    if (TwinState == Phase::Charging)
    {
        TurnRate = 55.f;
        TacticalHeight = GetActorLocation().Z;
        Speed = Spec.MaxSpeed*.28f;
        Strafe = 0;
        FVector Aim = Goal;
        Aim.Z = LockedZ;
        GlowPulse = 1.f - FMath::Max(0.f, StateTime)/.6f;
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
            for (FName Arm : {FName("Weapon_Arm_L"), FName("Weapon_Arm_R")})
                FX->BeamCharge(HullMesh->GetSocketLocation(Arm), Aim, GlowPulse);
        if (StateTime > .0001f) return;
        FlightCombat::FireTwinLaser(*HullMesh, Aim, Spec.WeaponDamage, false);
        TwinState = Phase::Sweeping;
        StateTime += FlightCombat::GetTwinLaserDuration();
        FireCooldown = FlightCombat::GetTwinLaserCycle();
    }
    if (TwinState == Phase::Sweeping)
    {
        TurnRate = FMath::Clamp(Spec.TurnRateDeg*.46f, 26.f, 32.f);
        TacticalHeight = GetActorLocation().Z;
        GlowPulse = 1.f;
        Speed = 0;
        Strafe = OrbitDir*Spec.MaxSpeed*.42f;
    }
    else
    {
        Heading = Heading.RotateAngleAxis(OrbitDir*125.f, FVector::UpVector);
        TacticalHeight = PeelZ;
        GlowPulse = FMath::Min(1.f, StateTime/1.4f);
        bSprint = true;
        Speed = Spec.MaxSpeed*1.18f;
        Strafe = OrbitDir*Spec.MaxSpeed*.95f;
    }
}

// Steer for where the target will be, so a crossing pass turns into a chase.
FVector AAIShip::LeadPursuit(const AActor* Target, float Seconds) const
{
    FVector Drift = FVector::ZeroVector;
    if (const auto* Ship = Cast<AAIShip>(Target)) Drift = Ship->GetVelocityVector();
    else if (const auto* Pilot = Cast<AFighterPawn>(Target)) Drift = Pilot->GetVelocityVector();
    const FVector To = Target->GetActorLocation() - GetActorLocation();
    return (To + (Drift*Seconds).GetClampedToMaxSize2D(To.Size2D()*.35)).GetSafeNormal2D();
}

// Circle a target at the given distance: bow-on from afar, broadside on the ring and
// turning out again when too close. Unlike a fixed bearing this never drifts away.
float AAIShip::RingBearing(float Dist, float Ring)
{
    return FMath::Clamp(90.f - 150.f*(Dist-Ring)/Ring, 8.f, 145.f);
}

float AAIShip::HoldDistance(const AActor* Other) const
{
    float Reach = HullHalfExtents.X;
    if (const auto* Ship = Cast<AAIShip>(Other)) Reach += Ship->HullHalfExtents.X;
    else if (const auto* Pilot = Cast<AFighterPawn>(Other)) Reach += Pilot->GetHullHalfExtents().X;
    return FSpaceGameConfig::Get().StandoffDistance + Reach;
}

// Wasps ram on purpose. Convoys and retreating ships keep to their route.
bool AAIShip::KeepsStandoff() const
{
    return FSpaceGameConfig::Get().StandoffDistance > 0 && !bCutsceneShip && Spec.Role != EAITacticalRole::Rammer &&
        (Behavior == EAIBehavior::Combat || Behavior == EAIBehavior::HoldBase ||
         Behavior == EAIBehavior::Patrol || Behavior == EAIBehavior::RegroupAtOutpost);
}

// Limit the closing speed so it runs out at the hold distance, and back off inside it.
// Light craft turn part of the speed they lose into a slide around the enemy instead of stopping.
void AAIShip::HoldStandoff(const AActor* Other, FVector& Course) const
{
    const FVector To = (Other->GetActorLocation() - GetActorLocation())*FVector(1,1,0);
    const double Room = To.Size2D() - HoldDistance(Other);
    const FVector Dir = To.GetSafeNormal2D();
    if (Dir.IsNearlyZero()) return;
    const double Closing = FVector::DotProduct(Course, Dir);
    const double Excess = Closing - FMath::Max(Room*.8, -.7*Spec.MaxSpeed);
    if (Excess <= 0) return;
    Course -= Dir*Excess;
    if (ShipLengthCm > 3000 || Closing <= 0) return;
    const FVector Side(-Dir.Y, Dir.X, 0);
    const double Drift = FVector::DotProduct(Course, Side);
    Course += Side*(FMath::Min(Excess, Closing)*.25*(FMath::Abs(Drift) > 100 ? FMath::Sign(Drift) : OrbitDir));
}

// Large warships light their afterburners for the last stretch into weapon range, so a
// line of capitals lands as one shove instead of a slow drift.
void AAIShip::PushAttack(const FVector& To, float Dist, float Hold, float Dt, FVector& Heading, float& Speed)
{
    const auto& Cfg = FSpaceGameConfig::Get();
    PushTimer -= Dt;
    PushCooldown -= Dt;
    if (PushTimer <= 0 && PushCooldown <= 0 && Cfg.CapitalPushDuration > 0 && CurrentShield > .3f*MaxShield &&
        Dist > Spec.WeaponRange*.8f && Dist < Spec.WeaponRange*1.45f && FVector::DotProduct(To, GetActorForwardVector()) > .8f)
    {
        PushTimer = Cfg.CapitalPushDuration;
        PushCooldown = PushTimer + Cfg.CapitalPushCooldown*FMath::FRandRange(.8f, 1.2f);
        UBattleAudio::Play(GetWorld(), TEXT("Boost"), GetActorLocation(), .34f, .2f);
    }
    if (PushTimer <= 0) return;
    // Ease off inside the ring rather than ramming the target.
    if (Dist < FMath::Max(Spec.WeaponRange*.45f, Hold + 1500.f)) { PushTimer = 0; return; }
    Heading = To;
    Speed = Spec.MaxSpeed*Cfg.CapitalPushSpeed;
    bSprint = true;
}

void AAIShip::SteerCombat(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe)
{
    using Role = EAITacticalRole;
    if ((bAce || Elite == EElite::Duelist) && Target) return SteerAce(Target, Dt, Heading, Speed, Strafe);
    if (Spec.Role == Role::LaserKiter) return SteerTwin(Target, Dt, Heading, Speed, Strafe);
    const FVector Here = GetActorLocation();
    if (Order == ECarrierOrder::EscortCarrier && ParentCarrier.IsValid())
    {
        const FVector Center = ParentCarrier->GetActorLocation();
        if (!Target || FVector::Dist2D(Target->GetActorLocation(), Center) > 30000)
        {
            PatrolAngle += Dt*.19f*OrbitDir;
            Heading = (Center + FVector(FMath::Cos(PatrolAngle), FMath::Sin(PatrolAngle), 0)*7800 - Here).GetSafeNormal2D();
            return;
        }
    }
    if (const auto* Pilot = bWingRecalled ? Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)) : nullptr)
    {
        // Keep station on the pilot and shoot only at what comes into the sights.
        const FVector Slot = Pilot->GetActorLocation() + FRotator(0, Pilot->GetActorRotation().Yaw, 0).RotateVector(WingPoint);
        const FVector Ahead = Pilot->GetActorForwardVector().GetSafeNormal2D();
        const FVector ToSlot = (Slot - Here)*FVector(1,1,0);
        const double Gap = ToSlot.Size();
        const double Cruise = Pilot->GetVelocityVector().Size2D();
        Heading = (ToSlot/FMath::Max(Gap, 4500.) + Ahead*FMath::Clamp(1. - Gap/9000., .05, 1.)).GetSafeNormal2D();
        Speed = FMath::Clamp(Cruise + FVector::DotProduct(ToSlot, GetActorForwardVector())*.6, 0., Spec.MaxSpeed*1.7);
        bSprint = Speed > Spec.MaxSpeed*1.15f;
        TacticalHeight = Slot.Z;
        if (Target && FireCooldown <= 0 && FVector::Dist2D(Target->GetActorLocation(), Here) < Spec.WeaponRange &&
            FVector::DotProduct((Target->GetActorLocation() - Here).GetSafeNormal2D(), GetActorForwardVector()) > .8f)
        {
            FireAt(Target);
            FireCooldown = NextFireDelay(1.f, 1.4f);
        }
        return;
    }
    if (!Target) { Speed = 0; return; }
    const FVector Goal = Target->GetActorLocation();
    const float Dist = FVector::Dist2D(Here, Goal);
    const float Hold = HoldDistance(Target);
    const FVector To = (Goal - Here).GetSafeNormal2D();
    auto Angle = [&](float Deg){ return To.RotateAngleAxis(Deg*OrbitDir, FVector::UpVector); };
    Heading = To;
    bool bFire = Dist <= Spec.WeaponRange;
    if (FallBackTimer > 0 && Spec.Role != Role::Rammer)
    {
        // Shield gone: weave back toward a friendly capital before going in again.
        Heading = Angle(150.f + 25.f*FMath::Sin(FormationTime*5));
        if (const auto* Cover = ScreenAnchor()) Heading = (Heading + (Cover->GetActorLocation()-Here).GetSafeNormal2D()*.6).GetSafeNormal2D();
        Speed *= 1.2f;
        bSprint = true;
        return;
    }
    if (bWingForming && Dist > Spec.WeaponRange)
    {
        // Close up around the wing while it advances. Leaders ease off, stragglers sprint.
        const FVector ToSlot = (WingPoint - Here)*FVector(1,1,0);
        Heading = (ToSlot.GetSafeNormal() + To*.35).GetSafeNormal2D();
        const double Behind = FVector::DotProduct(ToSlot, To);
        Speed *= FMath::GetMappedRangeValueClamped(FVector2D(0,9000), FVector2D(.25,1.25), FMath::Max(Behind, ToSlot.Size2D()*.6));
        bSprint = Behind > 9000;
        return;
    }
    if (!bFire) Speed *= WingPace;
    switch (Spec.Role)
    {
    case Role::Rammer:
        bSprint = Dist < 14000;
        TacticalHeight = Goal.Z + (bSprint ? 0.f : 1100.f*FMath::Cos(FormationTime*2.4f));
        if (!bSprint) Heading = Angle(34.f*FMath::Sin(FormationTime*2.4f));
        else
        {
            Speed *= 1.55f;
            if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
                FX->BayFlare(Here + GetActorForwardVector()*HullHalfExtents.X, FLinearColor(1,.12f,.01f), 1.f);
        }
        if (const auto* Victim = Cast<AAIShip>(Target))
            if (FlightCombat::HullsOverlap3D(Here, GetActorRotation().Yaw, HullHalfExtents, Goal, Victim->HullHalfExtents))
                ForceExplode(true);
        return;
    case Role::Interceptor:
        // Break off short of the hold distance, then swing straight back in. Running out to
        // 200 m let two fighters pass each other and never turn around. Each break is
        // followed by a committed run, or a pair would circle forever without firing.
        BreakTime -= Dt;
        if (!bBreakaway && BreakTime < -3.4f && Dist < Hold + FMath::Clamp(Spec.MaxSpeed*.8f, 2500.f, 4500.f))
        {
            bBreakaway = true;
            BreakTime = FMath::FRandRange(.8f,1.3f) * (bIsCarrierCraft ? .7f : 1.f);
        }
        if (bBreakaway && (BreakTime <= 0 || Dist > Hold + 9000.f))
        {
            bBreakaway = false;
            BreakTime = FMath::Min(BreakTime, 0.f);
        }
        if (!bBreakaway) Heading = LeadPursuit(Target, .25f);
        Speed *= bBreakaway ? 1.05f : FMath::GetMappedRangeValueClamped(FVector2f(Hold, Hold + 6500.f), FVector2f(.3f,1.05f), Dist);
        TacticalHeight = Goal.Z + OrbitDir*250.f;
        if (bBreakaway) { Heading = Angle(110.f); AttackTime = 0; return; }
        if (bFire && FireCooldown <= 0 && FVector::DotProduct(To,GetActorForwardVector()) > .87f)
        {
            FireAt(Target);
            if (AttackTime <= 0) { AttackTime = FMath::FRandRange(.8f,1.4f); FireCooldown = AttackTime; }
            else { AttackTime = 0; FireCooldown = NextFireDelay(.9f,1.3f); }
        }
        break;
    case Role::StrikeFighter:
        Heading = LeadPursuit(Target, .7f);
        Speed *= FMath::Clamp((Dist-FMath::Max(13500.f, Hold + 2500.f))/5000.f, -.45f, 1.f);
        Strafe = OrbitDir*Spec.MaxSpeed*.68f;
        break;
    case Role::Bomber:
        if (Dist > FMath::Max(20000.f, Hold + 8000.f)) bBreakaway = false;
        TacticalHeight = bBreakaway ? 2000.f : Dist > 25200 ? 1800.f : Goal.Z+300.f;
        if (bBreakaway) { Heading = Angle(144.f + 14.f*FMath::Sin(FormationTime*4)); return; }
        if (Dist <= 25200 && bFire && FireCooldown <= 0)
        {
            FireAt(Target);
            FireCooldown = bSecondShot ? 2.2f : .32f;
            bBreakaway = bSecondShot && Dist < FMath::Max(12500.f, Hold + 3000.f); // Keep pressing in until close.
            bSecondShot = !bSecondShot;
            if (bBreakaway) ASpaceEffectActor::SpawnHitSpark(GetWorld(), Here, FLinearColor::White, .8f);
        }
        break;
    case Role::EscortScreen:
        if (const auto* Anchor = ScreenAnchor(); Anchor && Dist > Spec.WeaponRange*1.5f)
        {
            const FVector Offset = Anchor->GetActorLocation() + To*6500 + Angle(90)*10500 - Here;
            Heading = Offset.GetSafeNormal2D();
            Speed *= FMath::Clamp(Offset.Size2D()/5000., .2, 1.);
        }
        else
        {
            Heading = Angle(RingBearing(Dist, FMath::Max(Spec.WeaponRange*.5f, Hold + 2000.f)));
            Speed *= bFire ? .8f : 1.f;
        }
        PushAttack(To, Dist, Hold, Dt, Heading, Speed);
        break;
    case Role::CapitalLine:
        TurnRate = FMath::Clamp(TurnRate,18.f,50.f);
        Heading = Angle(RingBearing(Dist, FMath::Max(Spec.WeaponRange*.6f, Hold + 2000.f)));
        Speed *= bFire ? .65f : 1.f;
        PushAttack(To, Dist, Hold, Dt, Heading, Speed);
        break;
    case Role::Carrier:
        TurnRate = FMath::Clamp(TurnRate,18.f,24.f);
        if (Dist < 20000 || CurrentShield < .3f*MaxShield)
        {
            Heading = Angle(130.f);
            if (auto* Anchor = ScreenAnchor())
                Heading = (Heading + (Anchor->GetActorLocation()-Here).GetSafeNormal2D()*.26).GetSafeNormal2D();
            Speed *= .75f;
        }
        else
        {
            Heading = Angle(Dist > 36000 ? 25.f : Dist < 28000 ? 125.f : 90.f);
            Speed *= Dist > 36000 ? 1.f : .55f;
        }
        break;
    default: break;
    }
    // Flank on the way in, closing the angle near weapon range.
    if (Dist > Spec.WeaponRange && !bBreakaway && PushTimer <= 0 && Spec.Role != Role::Carrier && Spec.Role != Role::EscortScreen)
        Heading = Heading.RotateAngleAxis(FlankAngle * FMath::Clamp((Dist-Spec.WeaponRange)/12000.f, 0.f, 1.f), FVector::UpVector);
    if (bFire && FireCooldown <= 0 && Spec.Role != Role::Bomber && Spec.Role != Role::Interceptor)
    {
        FireAt(Target);
        FireCooldown = NextFireDelay(.85f, 1.3f);
    }
}
