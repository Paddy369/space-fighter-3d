#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "CombatRegistry.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "FlightCombat.h"
#include "GameConfig.h"
#include "MissionOneDirector.h"
#include "SpaceEffectActor.h"

FVector AAIShip::BayLocation(int32 Index) const
{
    if (!BaySockets.IsEmpty()) return HullMesh->GetSocketLocation(BaySockets[Index % BaySockets.Num()]);
    // Legacy Fortress meshes have four radial launch positions but no bay sockets.
    const FVector Out = GetActorForwardVector().RotateAngleAxis(45.f + 90.f*(Index % 4), FVector::UpVector);
    return GetActorLocation() + Out * (.72 * HullHalfExtents.X);
}

void AAIShip::TickHangar(float Dt)
{
    if (!bIsCarrier || bCutsceneShip || Behavior == EAIBehavior::Retreat || CarrierLaunchRemaining <= 0) return;
    if ((CarrierLaunchTimer -= Dt) > 0) return;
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
        Craft->Order = Escorts < 2 ? ECarrierOrder::EscortCarrier : ECarrierOrder::StrikeWing;
        Craft->ParentCarrier = this;
        Craft->Velocity = Velocity + Out*1550.f;
        Craft->LaunchClearTimer = .75f;
        Craft->OrbitDir = Side;
        Craft->FlankAngle = Side * 28.f;
        if (!BurstLeader.IsValid()) BurstLeader = Craft;
        Craft->SquadLeader = BurstLeader;
        Craft->SquadId = BurstLeader->GetUniqueID();
        if (Escorts >= 2) Craft->SquadFocusTarget = SquadFocusTarget;
        LaunchedWing.Add(Craft);
        --CarrierLaunchRemaining;
        if (EmergencyCraft) --EmergencyCraft;
    }
    CarrierLaunchTimer = --BurstLeft ? Bay.Stagger : EmergencyCraft ? .5f :
        Cfg.CarrierLaunchInterval > 0 ? Cfg.CarrierLaunchInterval : Bay.Cooldown;
}

void AAIShip::CheckStationPhase()
{
    if (!IsStationary() || bCutsceneShip || CurrentHull <= 0) return;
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

void AAIShip::TickWreck(float Dt)
{
    DyingTime += Dt;
    if (DyingTime >= DyingDuration)
    {
        ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), Spec.ExplosionScale*1.15f);
        HullMesh->SetVisibility(false, true);
        Destroy();
        return;
    }
    if (!IsStationary())
    {
        AddActorWorldOffset(Velocity * Dt * .55f);
        HullMesh->AddLocalRotation(FRotator(-6*Dt, 0, 14*Dt));
    }
    if ((DamageSmokeTimer -= Dt) <= 0 && DyingTime < .85f*DyingDuration)
    {
        DamageSmokeTimer = FMath::FRandRange(.24f, .36f);
        const FVector Point = DamageSockets.IsEmpty() ? BayLocation(NextBayIndex++) :
            HullMesh->GetSocketLocation(DamageSockets[FMath::RandHelper(DamageSockets.Num())]);
        ASpaceEffectActor::SpawnExplosion(GetWorld(), Point, FMath::FRandRange(.55f, .95f));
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
        Strafe = OrbitDir*Spec.MaxSpeed*(Dist < 28800 ? .6f : .25f);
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

void AAIShip::SteerCombat(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe)
{
    using Role = EAITacticalRole;
    if (Spec.Role == Role::LaserKiter) return SteerTwin(Target, Dt, Heading, Speed, Strafe);
    const FVector Here = GetActorLocation();
    if (Order == ECarrierOrder::EscortCarrier && ParentCarrier.IsValid())
    {
        const FVector Center = ParentCarrier->GetActorLocation();
        if (!Target || FVector::Dist2D(Target->GetActorLocation(), Center) > 22000)
        {
            PatrolAngle += Dt*.19f*OrbitDir;
            Heading = (Center + FVector(FMath::Cos(PatrolAngle), FMath::Sin(PatrolAngle), 0)*7800 - Here).GetSafeNormal2D();
            return;
        }
    }
    if (!Target) { Speed = 0; return; }
    const FVector Goal = Target->GetActorLocation();
    const float Dist = FVector::Dist2D(Here, Goal);
    const FVector To = (Goal - Here).GetSafeNormal2D();
    auto Angle = [&](float Deg){ return To.RotateAngleAxis(Deg*OrbitDir, FVector::UpVector); };
    Heading = To;
    bool bFire = Dist <= Spec.WeaponRange;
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
        if (Dist < 8500) bBreakaway = true;
        if (Dist > 20000) bBreakaway = false;
        Speed *= 1.05f;
        TacticalHeight = Goal.Z + OrbitDir*600.f;
        if (bBreakaway) { Heading = Angle(110.f); AttackTime = 0; return; }
        if (bFire && FireCooldown <= 0 && FVector::DotProduct(To,GetActorForwardVector()) > .87f)
        {
            FireAt(Target);
            if (AttackTime <= 0) { AttackTime = FMath::FRandRange(.8f,1.4f); FireCooldown = AttackTime; }
            else { AttackTime = 0; FireCooldown = NextFireDelay(.9f,1.3f); }
        }
        break;
    case Role::StrikeFighter:
        Speed *= FMath::Clamp((Dist-19800.f)/6000.f, -.45f, 1.f);
        Strafe = OrbitDir*Spec.MaxSpeed*.68f;
        break;
    case Role::Bomber:
        if (Dist > 28800) bBreakaway = false;
        TacticalHeight = bBreakaway ? 2000.f : Dist > 25200 ? 1800.f : Goal.Z+300.f;
        if (bBreakaway) { Heading = Angle(144.f + 14.f*FMath::Sin(FormationTime*4)); return; }
        if (Dist <= 25200 && bFire && FireCooldown <= 0)
        {
            FireAt(Target);
            FireCooldown = bSecondShot ? 2.2f : .32f;
            bBreakaway = bSecondShot;
            bSecondShot = !bSecondShot;
            if (bBreakaway) ASpaceEffectActor::SpawnHitSpark(GetWorld(), Here, FLinearColor::White, .8f);
        }
        break;
    case Role::EscortScreen:
        if (const auto* Anchor = ScreenAnchor(); Anchor && Dist > 19500)
        {
            const FVector Offset = Anchor->GetActorLocation() + To*6500 + Angle(90)*10500 - Here;
            Heading = Offset.GetSafeNormal2D();
            Speed *= FMath::Clamp(Offset.Size2D()/5000., .2, 1.);
        }
        else Heading = Angle(FMath::Clamp(90.f+(22000.f-Dist)*.01f, 0.f, 135.f));
        break;
    case Role::CapitalLine:
        TurnRate = FMath::Clamp(TurnRate,18.f,34.f);
        Heading = Angle(Dist > 34200 ? 28.f : Dist > 25800 ? 45.f : 110.f);
        Speed *= Dist > 34200 ? .65f : .35f;
        Strafe = Spec.MaxSpeed*OrbitDir*.35f;
        break;
    case Role::Carrier:
        TurnRate = FMath::Clamp(TurnRate,18.f,24.f);
        bFire &= Dist < 26400;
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
            Speed *= Dist > 36000 ? .8f : .38f;
        }
        break;
    default: break;
    }
    if (Dist > Spec.WeaponRange && !bBreakaway && Spec.Role != Role::Carrier && Spec.Role != Role::EscortScreen)
        Heading = Heading.RotateAngleAxis(FlankAngle, FVector::UpVector);
    if (bFire && FireCooldown <= 0 && Spec.Role != Role::Bomber && Spec.Role != Role::Interceptor)
    {
        FireAt(Target);
        FireCooldown = NextFireDelay(.85f, 1.3f);
    }
}
