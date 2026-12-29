#include "AIShip.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "FighterProjectile.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "MissionOneDirector.h"
#include "SpaceEffectActor.h"

AAIShip::AAIShip()
{
	PrimaryActorTick.bCanEverTick = true;

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetGenerateOverlapEvents(true);
	HullMesh->SetNotifyRigidBodyCollision(true);
	RootComponent = HullMesh;
}

void AAIShip::ConfigureShip(FName InShipKey, EShipFaction InFaction, const FString& Callsign)
{
	ShipKey = InShipKey;
	Faction = InFaction;
	if (const FShipSpec* Found = FShipCatalog::Find(InShipKey))
	{
		Spec = *Found;
	}
	else
	{
		Spec = FShipCatalog::GetAll()[0];
	}

	DisplayName = Callsign.IsEmpty() ? Spec.DisplayName : Callsign;
	MaxShield = Spec.MaxShield;
	MaxHull = Spec.MaxHull;
	CurrentShield = MaxShield;
	CurrentHull = MaxHull;
	bDestroyed = false;
	bEscaped = false;

	PatrolAngle = FMath::FRandRange(0.f, 2.f * PI);
	OrbitDir = FMath::RandBool() ? 1.f : -1.f;
	FireCooldown = FMath::FRandRange(0.3f, Spec.FireInterval * 1.5f);
	WeaveOffset = FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.f).GetSafeNormal();

	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Spec.MeshPath))
	{
		HullMesh->SetStaticMesh(Mesh);
		ShipLengthCm = FMath::Max(900.f, static_cast<float>(Mesh->GetBoundingBox().GetSize().X));
	}

	WeaponSockets.Empty();
	BaySockets.Empty();
	for (const FName SName : HullMesh->GetAllSocketNames())
	{
		const FString Label = SName.ToString();
		if (Label.StartsWith(TEXT("Weapon_")))
		{
			WeaponSockets.Add(SName);
		}
		else if (Label.StartsWith(TEXT("Bay_")))
		{
			BaySockets.Add(SName);
		}
	}

	bIsCarrier = (InShipKey == FName(TEXT("chrysalis")) || InShipKey == FName(TEXT("calyx")) || InShipKey == FName(TEXT("haven")));
	bIsTransport = (InShipKey == FName(TEXT("atlas")) || InShipKey == FName(TEXT("nymph")));
	CarrierLaunchTimer = FMath::FRandRange(5.5f, 8.5f);
	CarrierLaunchRemaining = (InShipKey == FName(TEXT("chrysalis")) || InShipKey == FName(TEXT("haven"))) ? 6 : 4;
	NextBayIndex = 0;

	if (Spec.MaxSpeed <= 1.f)
	{
		Behavior = EAIBehavior::StationaryOutpost;
	}

	FVector Loc = GetActorLocation();
	Loc.Z = 0.f;
	SetActorLocation(Loc);

	AttachExhaust();
	ASpaceEffectActor::SpawnWarpFlash(GetWorld(), Loc,
	                                  FShipCatalog::FactionAccent(Faction),
	                                  FMath::Clamp(ShipLengthCm / 2200.f, 0.7f, 4.2f));
}

void AAIShip::AttachExhaust()
{
	for (UStaticMeshComponent* Plume : ExhaustPlumes)
	{
		if (Plume) Plume->DestroyComponent();
	}
	ExhaustPlumes.Empty();

	if (Behavior == EAIBehavior::StationaryOutpost) return;

	UStaticMesh* ConeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UMaterialInterface* PlumeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_EnginePlume.M_EnginePlume"));
	if (!ConeMesh || !PlumeMat || !HullMesh->GetStaticMesh()) return;

	const float Scale = FMath::Clamp(ShipLengthCm / 1600.f, 0.5f, 5.5f);
	const FLinearColor Color = FShipCatalog::FactionAccent(Faction);

	for (const FName SocketName : HullMesh->GetAllSocketNames())
	{
		if (!SocketName.ToString().StartsWith(TEXT("Engine_"))) continue;

		UStaticMeshComponent* Plume = NewObject<UStaticMeshComponent>(this);
		Plume->SetStaticMesh(ConeMesh);
		Plume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Plume->SetCastShadow(false);
		Plume->SetupAttachment(HullMesh, SocketName);
		Plume->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
		Plume->SetRelativeLocation(FVector(165.f * Scale, 0.f, 0.f));
		Plume->SetRelativeScale3D(FVector(1.05f * Scale, 1.05f * Scale, 3.6f * Scale));
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(PlumeMat, Plume);
		MID->SetVectorParameterValue(TEXT("FlameColor"), Color);
		Plume->SetMaterial(0, MID);
		Plume->RegisterComponent();
		ExhaustPlumes.Add(Plume);
	}
}

void AAIShip::TriggerWarpOut()
{
	if (bDestroyed) return;
	Behavior = EAIBehavior::Retreat;
	RetreatTimer = 0.f;
	bWarpingOut = true;
}

void AAIShip::ForceExplode(bool bSplashEnemies)
{
	if (bDestroyed) return;
	bDestroyed = true;
	HullMesh->SetVisibility(false, true);
	HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), Spec.ExplosionScale);

	if (bSplashEnemies)
	{
		const FVector MyLoc = GetActorLocation();
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (*It == this || It->bDestroyed || It->Faction == Faction) continue;
			if (FVector::Dist2D(MyLoc, It->GetActorLocation()) < 11000.f)
			{
				UGameplayStatics::ApplyDamage(*It, 1600.f, nullptr, this, UDamageType::StaticClass());
			}
		}
	}

	if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
	{
		It->NotifyShipDestroyed(this);
	}
	SetLifeSpan(0.05f);
}

float AAIShip::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                          AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || DamageAmount <= 0.f) return 0.f;

	TimeSinceHit = 0.f;
	float Remainder = DamageAmount * IncomingDamageMultiplier;

	if (CurrentShield > 0.f)
	{
		const float Absorbed = FMath::Min(CurrentShield, Remainder);
		CurrentShield -= Absorbed;
		Remainder -= Absorbed;
		ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(),
		                                     FShipCatalog::FactionAccent(Faction),
		                                     FMath::Clamp(ShipLengthCm / 1500.f, 0.8f, 5.2f));
	}
	if (Remainder > 0.f)
	{
		CurrentHull = FMath::Max(0.f, CurrentHull - Remainder);
	}
	if (CurrentHull <= 0.f)
	{
		ForceExplode(Spec.bIsRammer);
	}
	return Applied;
}

AActor* AAIShip::AcquireTarget() const
{
	const FVector MyLoc = GetActorLocation();
	AActor* Best = nullptr;
	float BestScore = TNumericLimits<float>::Max();

	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bEscaped || It->Faction == Faction || It->bCutsceneShip != bCutsceneShip) continue;
		float Dist = FVector::Dist2D(MyLoc, It->GetActorLocation());
		if (Behavior == EAIBehavior::HoldBase && Dist > DefenseRadius) continue;
		if (Behavior == EAIBehavior::EscortToJump && Dist > 18000.f) continue;
		if (Behavior == EAIBehavior::TransportRun && Dist > Spec.WeaponRange * 0.72f) continue;

		if (Behavior == EAIBehavior::Rammer && It->GetShipLengthCm() > 5000.f)
		{
			Dist *= 0.30f;
		}
		else if (Faction == EShipFaction::Terran && It->bIsTransport)
		{
			Dist *= 0.80f;
		}
		else if (Faction == EShipFaction::Terran && It->bIsAlliedObjective)
		{
			Dist *= 0.88f;
		}
		if (Dist < BestScore)
		{
			BestScore = Dist;
			Best = *It;
		}
	}

	if (Faction == EShipFaction::Terran && !bCutsceneShip)
	{
		if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
		{
			if (!Player->bDestroyed && !Player->IsInCutscene())
			{
				const float Dist = FVector::Dist2D(MyLoc, Player->GetActorLocation()) * 1.1f;
				if (Dist < BestScore)
				{
					Best = Player;
				}
			}
		}
	}
	return Best;
}

void AAIShip::FireAt(const AActor* Target)
{
	if (!Target || !GetWorld() || Spec.WeaponDamage <= 0.f) return;

	const FVector TargetLoc(Target->GetActorLocation().X, Target->GetActorLocation().Y, 0.f);
	const FLinearColor Color = FShipCatalog::FactionBolt(Faction);
	const float BoltSpeed = 16500.f;

	auto SpawnBolt = [this, TargetLoc, Color, BoltSpeed](const FVector& Origin)
	{
		const FVector FlatOrigin(Origin.X, Origin.Y, 0.f);
		FVector Dir(TargetLoc.X - FlatOrigin.X, TargetLoc.Y - FlatOrigin.Y, 0.f);
		Dir = Dir.GetSafeNormal();
		Dir = FMath::VRandCone(Dir, FMath::DegreesToRadians(bCutsceneShip ? 6.0f : 3.8f));
		Dir.Z = 0.f;
		Dir = Dir.GetSafeNormal();

		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AFighterProjectile* Bolt = GetWorld()->SpawnActor<AFighterProjectile>(
			AFighterProjectile::StaticClass(),
			FlatOrigin + Dir * (ShipLengthCm * 0.16f + 160.f),
			Dir.Rotation(), Params))
		{
			Bolt->InitProjectile(this, Dir * BoltSpeed, Color, Faction,
			                     bCutsceneShip ? Spec.WeaponDamage * 0.85f : Spec.WeaponDamage * 0.65f,
			                     ShipLengthCm > 4500.f ? 1.45f : 0.88f);
		}
	};

	if (WeaponSockets.Num() > 0 && Behavior == EAIBehavior::StationaryOutpost)
	{
		for (const FName SName : WeaponSockets)
		{
			SpawnBolt(HullMesh->GetSocketTransform(SName, RTS_World).GetLocation());
		}
	}
	else if (WeaponSockets.Num() > 0)
	{
		const int32 MaxShots = FMath::Min(2, WeaponSockets.Num());
		for (int32 i = 0; i < MaxShots; ++i)
		{
			SpawnBolt(HullMesh->GetSocketTransform(WeaponSockets[i], RTS_World).GetLocation());
		}
	}
	else
	{
		SpawnBolt(GetActorLocation() + GetActorForwardVector() * (ShipLengthCm * 0.56f));
	}
}

void AAIShip::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bDestroyed || bEscaped) return;

	const float Dt = FMath::Min(DeltaTime, 0.05f);
	TimeSinceHit += Dt;
	FireCooldown = FMath::Max(0.f, FireCooldown - Dt);
	BreakOffTimer = FMath::Max(0.f, BreakOffTimer - Dt);

	if (!bCutsceneShip && TimeSinceHit >= 5.5f && CurrentShield < MaxShield)
	{
		CurrentShield = FMath::Min(MaxShield, CurrentShield + 10.f * Dt);
	}

	// Active carriers periodically launch interceptors from Bay_* sockets.
	if (bIsCarrier && !bCutsceneShip && CarrierLaunchRemaining > 0 && Behavior != EAIBehavior::Retreat)
	{
		CarrierLaunchTimer -= Dt;
		if (CarrierLaunchTimer <= 0.f)
		{
			CarrierLaunchTimer = 11.5f;
			int32 FactionAlive = 0;
			for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
			{
				if (!It->bDestroyed && !It->bEscaped && !It->bCutsceneShip && It->Faction == Faction)
				{
					FactionAlive++;
				}
			}
			if (FactionAlive < 14)
			{
				FVector SpawnLoc = GetActorLocation() + GetActorRightVector() * (OrbitDir * 2400.f);
				if (BaySockets.Num() > 0)
				{
					const FName BayName = BaySockets[NextBayIndex % BaySockets.Num()];
					NextBayIndex++;
					SpawnLoc = HullMesh->GetSocketTransform(BayName, RTS_World).GetLocation();
				}
				SpawnLoc.Z = 0.f;
				const FName CraftKey = (Faction == EShipFaction::Katuri)
					? (FMath::RandBool() ? FName(TEXT("mite")) : FName(TEXT("scarab")))
					: (FMath::RandBool() ? FName(TEXT("dart")) : FName(TEXT("kestrel")));
				if (TActorIterator<AMissionOneDirector> DirIt(GetWorld()); DirIt)
				{
					DirIt->SpawnCarrierCraft(this, CraftKey, SpawnLoc, GetActorRotation());
					CarrierLaunchRemaining--;
				}
			}
		}
	}

	// Stationary outposts stay anchored and fire 360° defense volleys.
	if (Behavior == EAIBehavior::StationaryOutpost)
	{
		AActor* Target = AcquireTarget();
		if (Target && FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Target->GetActorLocation()) <= Spec.WeaponRange)
		{
			FireAt(Target);
			FireCooldown = Spec.FireInterval * FMath::FRandRange(0.85f, 1.2f);
		}
		return;
	}

	FVector DesiredDir = GetActorForwardVector();
	DesiredDir.Z = 0.f;
	float DesiredSpeed = Spec.MaxSpeed;

	if (Behavior == EAIBehavior::Retreat)
	{
		RetreatTimer += Dt;
		DesiredDir = FVector(GetActorLocation().X + 18000.f, GetActorLocation().Y + 10000.f, 0.f).GetSafeNormal();
		DesiredSpeed = Spec.MaxSpeed * 2.2f;
		if (RetreatTimer >= 4.2f && bWarpingOut)
		{
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(),
			                                  FShipCatalog::FactionAccent(Faction),
			                                  FMath::Clamp(ShipLengthCm / 2000.f, 0.9f, 4.0f));
			bDestroyed = true;
			Destroy();
			return;
		}
	}
	else if (Behavior == EAIBehavior::EscortToJump)
	{
		const FVector ToJump(JumpPointLocation.X - GetActorLocation().X, JumpPointLocation.Y - GetActorLocation().Y, 0.f);
		if (ToJump.Size2D() < 2600.f)
		{
			bEscaped = true;
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(),
			                                  FLinearColor(1.0f, 0.85f, 0.28f),
			                                  FMath::Clamp(ShipLengthCm / 1800.f, 1.2f, 3.8f));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				It->NotifyShipEscaped(this);
			}
			Destroy();
			return;
		}
		DesiredDir = ToJump.GetSafeNormal();
		DesiredSpeed = Spec.MaxSpeed * 0.62f;

		if (AActor* Threat = AcquireTarget())
		{
			if (FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation()) < Spec.WeaponRange)
			{
				FireAt(Threat);
				FireCooldown = Spec.FireInterval * FMath::FRandRange(0.9f, 1.3f);
			}
		}
	}
	else if (Behavior == EAIBehavior::TransportRun)
	{
		const FVector ToJump(JumpPointLocation.X - GetActorLocation().X, JumpPointLocation.Y - GetActorLocation().Y, 0.f);
		const float DockDist = (Faction == EShipFaction::Katuri) ? 9200.f : 2800.f;
		if (ToJump.Size2D() < DockDist)
		{
			bEscaped = true;
			const FLinearColor FlashCol = (Faction == EShipFaction::Terran)
				? FLinearColor(1.0f, 0.42f, 0.18f)
				: FLinearColor(0.32f, 0.96f, 0.86f);
			ASpaceEffectActor::SpawnWarpFlash(GetWorld(), GetActorLocation(), FlashCol,
			                                  FMath::Clamp(ShipLengthCm / 1800.f, 1.2f, 3.8f));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				if (Faction == EShipFaction::Terran)
				{
					It->NotifyEnemyTransportEscaped(this);
				}
				else
				{
					It->NotifySupplyDelivered(this);
				}
			}
			Destroy();
			return;
		}
		DesiredDir = ToJump.GetSafeNormal();
		DesiredSpeed = Spec.MaxSpeed * (Faction == EShipFaction::Terran ? 0.54f : 0.62f);

		if (AActor* Threat = AcquireTarget())
		{
			if (FireCooldown <= 0.f && FVector::Dist2D(GetActorLocation(), Threat->GetActorLocation()) < Spec.WeaponRange * 0.72f)
			{
				FireAt(Threat);
				FireCooldown = Spec.FireInterval * FMath::FRandRange(1.0f, 1.4f);
			}
		}
	}
	else if (Behavior == EAIBehavior::Patrol || Behavior == EAIBehavior::HoldBase)
	{
		AActor* Threat = (Behavior == EAIBehavior::HoldBase) ? AcquireTarget() : nullptr;
		if (Threat)
		{
			const FVector ToThreat(Threat->GetActorLocation().X - GetActorLocation().X,
			                       Threat->GetActorLocation().Y - GetActorLocation().Y, 0.f);
			const float Dist = ToThreat.Size2D();
			// Orbit loosely around base while turning guns toward nearby attackers.
			DesiredDir = ToThreat.GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * (Dist > 6000.f ? 0.55f : 0.25f);
			if (FireCooldown <= 0.f && Dist < Spec.WeaponRange &&
				FVector::DotProduct(GetActorForwardVector(), DesiredDir) > FMath::Cos(FMath::DegreesToRadians(35.f)))
			{
				FireAt(Threat);
				FireCooldown = Spec.FireInterval * FMath::FRandRange(0.9f, 1.3f);
			}
		}
		else
		{
			PatrolAngle += OrbitDir * (0.20f * Dt);
			const FVector Goal(HomeLocation.X + FMath::Cos(PatrolAngle) * PatrolRadius,
			                   HomeLocation.Y + FMath::Sin(PatrolAngle) * PatrolRadius, 0.f);
			DesiredDir = (Goal - GetActorLocation()).GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * 0.45f;
		}
		// Keep mobile defenders clear of colossal stationary outposts/starbases.
		FVector StationAvoid = FVector::ZeroVector;
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (*It == this || It->bDestroyed || !It->IsStationary()) continue;
			const FVector Diff(GetActorLocation().X - It->GetActorLocation().X,
			                   GetActorLocation().Y - It->GetActorLocation().Y, 0.f);
			const float D = Diff.Size2D();
			const float MinSep = (ShipLengthCm + It->GetShipLengthCm()) * 0.60f + 1600.f;
			if (D > 1.f && D < MinSep)
			{
				StationAvoid += Diff.GetSafeNormal() * ((MinSep - D) / MinSep);
			}
		}
		if (!StationAvoid.IsNearlyZero())
		{
			DesiredDir = (DesiredDir + StationAvoid * 2.2f).GetSafeNormal();
		}
	}
	else
	{
		AActor* Target = AcquireTarget();
		if (Target)
		{
			const FVector ToTarget(Target->GetActorLocation().X - GetActorLocation().X,
			                       Target->GetActorLocation().Y - GetActorLocation().Y, 0.f);
			const float Dist = ToTarget.Size2D();
			DesiredDir = ToTarget.GetSafeNormal();

			if (Behavior == EAIBehavior::Rammer)
			{
				DesiredSpeed = Spec.MaxSpeed * 1.4f;
				if (Dist < FMath::Max(2200.f, ShipLengthCm * 1.25f))
				{
					ForceExplode(true);
					return;
				}
			}
			else
			{
				if (Dist < FMath::Max(3200.f, ShipLengthCm * 1.9f))
				{
					BreakOffTimer = 2.6f;
					WeaveOffset = FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.f).GetSafeNormal();
				}
				if (BreakOffTimer > 0.f)
				{
					DesiredDir = (-DesiredDir + WeaveOffset * 0.85f).GetSafeNormal();
				}

				FVector Separation = FVector::ZeroVector;
				for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
				{
					if (*It == this || It->bDestroyed) continue;
					const FVector Diff(GetActorLocation().X - It->GetActorLocation().X,
					                   GetActorLocation().Y - It->GetActorLocation().Y, 0.f);
					const float D = Diff.Size2D();
					const float MinSep = It->IsStationary()
						? (ShipLengthCm + It->GetShipLengthCm()) * 0.60f + 1600.f
						: (ShipLengthCm + It->GetShipLengthCm()) * 0.95f + 1200.f;
					if (D > 1.f && D < MinSep)
					{
						const float Weight = It->IsStationary() ? 2.2f : 1.0f;
						Separation += Diff.GetSafeNormal() * (((MinSep - D) / MinSep) * Weight);
					}
				}
				DesiredDir = (DesiredDir + Separation * 1.4f).GetSafeNormal();

				const float Align = FVector::DotProduct(GetActorForwardVector(), ToTarget.GetSafeNormal());
				if (FireCooldown <= 0.f && Dist < Spec.WeaponRange && Align > FMath::Cos(FMath::DegreesToRadians(26.f)))
				{
					FireAt(Target);
					FireCooldown = Spec.FireInterval * FMath::FRandRange(0.85f, 1.3f);
				}
			}
		}
		else
		{
			DesiredDir = FVector(HomeLocation.X - GetActorLocation().X, HomeLocation.Y - GetActorLocation().Y, 0.f).GetSafeNormal();
			DesiredSpeed = Spec.MaxSpeed * 0.55f;
		}
	}

	DesiredDir.Z = 0.f;
	if (!DesiredDir.IsNearlyZero())
	{
		const FRotator CurrentRot(0.f, GetActorRotation().Yaw, 0.f);
		const FRotator TargetRot(0.f, DesiredDir.Rotation().Yaw, 0.f);
		const float TurnDiff = FMath::FindDeltaAngleDegrees(CurrentRot.Yaw, TargetRot.Yaw);
		const FRotator NewRot = FMath::RInterpConstantTo(CurrentRot, TargetRot, Dt, Spec.TurnRateDeg);
		SetActorRotation(FRotator(0.f, NewRot.Yaw, 0.f));

		VisualBankDeg = FMath::FInterpTo(VisualBankDeg, FMath::Clamp(TurnDiff * 0.55f, -26.f, 26.f), Dt, 5.f);
		HullMesh->SetRelativeRotation(FRotator(0.f, 0.f, VisualBankDeg));
	}

	Velocity = FMath::VInterpTo(Velocity, GetActorForwardVector() * DesiredSpeed, Dt, 2.4f);
	Velocity.Z = 0.f;
	AddActorWorldOffset(Velocity * Dt, false);

	FVector Loc = GetActorLocation();
	Loc.Z = 0.f;
	SetActorLocation(Loc);
}
