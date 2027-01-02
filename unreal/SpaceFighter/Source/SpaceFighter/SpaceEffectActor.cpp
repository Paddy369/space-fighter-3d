#include "SpaceEffectActor.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FighterPawn.h"
#include "GameMenu.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	TWeakObjectPtr<UMaterialInterface> CachedWarpMat;
	TWeakObjectPtr<UMaterialInterface> CachedExpMat;
	TWeakObjectPtr<UMaterialInterface> CachedRingMat;
	TWeakObjectPtr<UMaterialInterface> CachedShieldMat;
	TMap<TWeakObjectPtr<AActor>, TWeakObjectPtr<ASpaceEffectActor>> ActiveShieldRipples;
	TArray<TWeakObjectPtr<ASpaceEffectActor>> ActiveLitEffects;

	UMaterialInterface* GetCachedMaterial(TWeakObjectPtr<UMaterialInterface>& Slot, const TCHAR* Path)
	{
		if (UMaterialInterface* Existing = Slot.Get()) return Existing;
		UMaterialInterface* Loaded = LoadObject<UMaterialInterface>(nullptr, Path);
		Slot = Loaded;
		return Loaded;
	}

	bool ClaimCombatLightSlot(ASpaceEffectActor* Effect)
	{
		if (!Effect || !Effect->GetWorld()) return false;
		const UWorld* World = Effect->GetWorld();
		int32 CountInWorld = 0;
		for (int32 I = ActiveLitEffects.Num() - 1; I >= 0; --I)
		{
			ASpaceEffectActor* Item = ActiveLitEffects[I].Get();
			if (!IsValid(Item))
			{
				ActiveLitEffects.RemoveAtSwap(I, 1, EAllowShrinking::No);
				continue;
			}
			if (Item->GetWorld() == World) ++CountInWorld;
		}
		if (CountInWorld >= 10) return false;
		ActiveLitEffects.Add(Effect);
		return true;
	}
}

ASpaceEffectActor::ASpaceEffectActor()
{
	PrimaryActorTick.bCanEverTick = true;

	FlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("FlashLight"));
	FlashLight->SetCastShadows(false);
	FlashLight->SetIntensity(0.f);
	RootComponent = FlashLight;

	CoreMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreMesh"));
	CoreMesh->SetupAttachment(FlashLight);
	CoreMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CoreMesh->SetCastShadow(false);

	RingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RingMesh"));
	RingMesh->SetupAttachment(FlashLight);
	RingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RingMesh->SetCastShadow(false);
	RingMesh->SetVisibility(false);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereAsset.Succeeded())
	{
		CoreMesh->SetStaticMesh(SphereAsset.Object);
	}

	static ConstructorHelpers::FObjectFinder<UStaticMesh> PlaneAsset(
		TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (PlaneAsset.Succeeded())
	{
		RingMesh->SetStaticMesh(PlaneAsset.Object);
	}
}

void ASpaceEffectActor::InitEffect(ESpaceEffectType InType, const FLinearColor& Color, float InScale, float InDuration)
{
	EffectType = InType;
	BaseScale = FMath::Max(0.25f, InScale);
	Duration = FMath::Max(0.06f, InDuration);
	Elapsed = 0.f;

	FlashLight->SetLightColor(Color);

	if (EffectType == ESpaceEffectType::WarpFlash)
	{
		PeakIntensity = ClaimCombatLightSlot(this) ? 150000.f * BaseScale : 0.f;
		FlashLight->SetAttenuationRadius(9200.f * BaseScale);
		CoreMesh->SetVisibility(false);
		RingMesh->SetVisibility(true);
		if (UMaterialInterface* Mat = GetCachedMaterial(CachedWarpMat, TEXT("/Game/Materials/M_WarpPortal.M_WarpPortal")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, RingMesh);
			MID->SetVectorParameterValue(TEXT("PortalColor"), Color);
			RingMesh->SetMaterial(0, MID);
		}
	}
	else if (EffectType == ESpaceEffectType::ShipExplosion || EffectType == ESpaceEffectType::PickupRing)
	{
		const bool bPickup = EffectType == ESpaceEffectType::PickupRing;
        PeakIntensity = !bPickup && ClaimCombatLightSlot(this) ? 120000.f * BaseScale : 0.f;
		if (const auto* Menu = USpaceMenuSubsystem::Get(GetWorld())) PeakIntensity *= Menu->GetFlashIntensity();
		FlashLight->SetAttenuationRadius(8500.f * BaseScale);
		CoreMesh->SetStaticMesh(RingMesh->GetStaticMesh());
        CoreMesh->SetVisibility(!bPickup);
		CoreMesh->SetTranslucentSortPriority(1);
		CoreMesh->SetRelativeScale3D(FVector(26.f * BaseScale, 26.f * BaseScale, 1.f));
		BlastRoll = FRandomStream(GetUniqueID()).FRandRange(-PI, PI);
		bRing = bPickup || BaseScale >= 1.2f;
		RingMesh->SetVisibility(bRing);
		if (UMaterialInterface* ExpMat = GetCachedMaterial(CachedExpMat, TEXT("/Game/Materials/M_ExplosionCore.M_ExplosionCore")))
		{
			UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(ExpMat, CoreMesh);
			CoreMesh->SetMaterial(0, CoreMID);
		}
		if (UMaterialInterface* RingMat = GetCachedMaterial(CachedRingMat, TEXT("/Game/Materials/M_ShockwaveRing.M_ShockwaveRing")))
		{
			UMaterialInstanceDynamic* RingMID = UMaterialInstanceDynamic::Create(RingMat, RingMesh);
			RingMesh->SetMaterial(0, RingMID);
            if (bPickup) RingMID->SetVectorParameterValue(TEXT("RingTint"),Color);
            else RingMID->SetScalarParameterValue(TEXT("Gain"),.8f);
		}
	}
	else if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		PeakIntensity = ClaimCombatLightSlot(this) ? 48000.f * BaseScale : 0.f;
		FlashLight->SetAttenuationRadius(4200.f * BaseScale);
		CoreMesh->SetRelativeScale3D(FVector(18.f * BaseScale));
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = GetCachedMaterial(CachedShieldMat, TEXT("/Game/Materials/M_ShieldHit.M_ShieldHit")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("ShieldColor"), Color);
			CoreMesh->SetMaterial(0, MID);
		}
	}

	UpdateVisuals(0.f);
	SetLifeSpan(Duration + 0.08f);
}

// Wrap the shell around the hull instead of a sphere around its length.
void ASpaceEffectActor::FitShield()
{
	FVector Half = FVector::ZeroVector;
	if (const auto* Ship = Cast<AAIShip>(ProtectedShip.Get())) Half = Ship->GetHullHalfExtents();
	else if (const auto* Pilot = Cast<AFighterPawn>(ProtectedShip.Get())) Half = Pilot->GetHullHalfExtents();
	if (Half.X < 1.) return;
	const double Least = Half.GetMax() * .42;
	CoreMesh->SetRelativeScale3D(FVector(FMath::Max(Half.X,Least)*1.24+60, FMath::Max(Half.Y,Least)*1.24+60,
	                                     FMath::Max(Half.Z,Least)*1.24+60) / 50.);
	SetActorRotation(ProtectedShip->GetActorRotation());
}

void ASpaceEffectActor::RefreshShieldRipple(const FLinearColor& Color, float InScale, const FVector& ContactAxis)
{
	BaseScale = FMath::Max(0.25f, InScale);
	Elapsed = 0.f;
	Duration = 0.44f;
	CoreMesh->SetRelativeScale3D(FVector(18.f * BaseScale));
	FlashLight->SetLightColor(Color);
	if (auto* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
	{
		MID->SetVectorParameterValue(TEXT("ShieldColor"), Color);
		MID->SetVectorParameterValue(TEXT("Contact"), FLinearColor(ContactAxis));
		MID->SetScalarParameterValue(TEXT("Life"), 0.f);
	}
	SetLifeSpan(Duration + 0.08f);
	UpdateVisuals(0.f);
}

void ASpaceEffectActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Elapsed += DeltaTime;
	// Heavy ships come apart in a chain of smaller blasts.
	while (Echoes > 0 && Elapsed >= NextEcho)
	{
		--Echoes;
		NextEcho += FMath::FRandRange(.09f, .17f);
		const FVector Offset = FMath::VRand() * FVector(1, 1, .4) * (BaseScale * 620.f);
		const float Part = BaseScale * FMath::FRandRange(.26f, .42f);
		if (auto* Blast = SpawnBlast(GetWorld(), GetActorLocation() + Offset, Part)) Blast->bRing = false;
	}
	if (Elapsed >= Duration && !Arrival.IsValid()) { Destroy(); return; }
	if (Elapsed < 0.f) return;

	if (AAIShip* Ship = Arrival.Get())
	{
		if (Ship->bDestroyed) { Destroy(); return; }
		if (IsHidden())
		{
			SetActorHiddenInGame(false);
			UBattleAudio::Play(GetWorld(), TEXT("Rift"), GetActorLocation(), 0.32f, 0.38f);
		}
		const float Travel = FMath::SmoothStep(0.28f, 0.95f, Elapsed);
		const float Reveal = FMath::SmoothStep(0.27f, 0.56f, Elapsed);
		const float Distance = FMath::Clamp(Ship->GetShipLengthCm() * 0.78f, 1750.f, 3900.f);
		SetActorLocationAndRotation(Ship->GetActorLocation() - Ship->GetActorForwardVector() * Distance,
			Ship->GetActorRotation());
		Ship->HullMesh->SetRelativeLocation(FVector(-Distance * (1.f - Travel), 0, 0));
		const float Pinch = FMath::Lerp(.42f,1.f,Reveal);
        Ship->HullMesh->SetRelativeScale3D(NormalScale*FVector(FMath::Lerp(2.85f,1.f,Reveal),Pinch,Pinch));
        Ship->HullMesh->SetCustomPrimitiveDataFloat(7, Travel);
        if (Elapsed >= .30f && Elapsed-DeltaTime < .30f)
            if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
                FX->WarpFlare(GetActorLocation(), FShipCatalog::FactionAccent(Ship->GetLivery()));
		if (Elapsed >= 0.28f && Ship->IsHidden()) Ship->SetActorHiddenInGame(false);
		if (Elapsed >= 0.95f)
		{
			Ship->HullMesh->SetRelativeScale3D(NormalScale);
			Ship->HullMesh->SetRelativeLocation(FVector::ZeroVector);
			Ship->HullMesh->SetCustomPrimitiveDataFloat(7, 0.f);
            Ship->bArriving = false;
			Ship->SetActorEnableCollision(true);
			Arrival.Reset();
		}
	}

	UpdateVisuals(FMath::Clamp(Elapsed / Duration, 0.f, 1.f));
}

void ASpaceEffectActor::UpdateVisuals(float T)
{
	if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		if (const AActor* Ship = ProtectedShip.Get()) SetActorLocation(Ship->GetActorLocation());
		FlashLight->SetIntensity(PeakIntensity * FMath::Square(1.f - T));
		if (auto* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("Life"), T);
		}
		return;
	}

	const APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector ToEye = Eye ? (Eye->GetCameraLocation() - GetActorLocation()).GetSafeNormal() : FVector::UpVector;
	auto* Ring = Cast<UMaterialInstanceDynamic>(RingMesh->GetMaterial(0));
	if (EffectType == ESpaceEffectType::WarpFlash)
	{
		// Keep the gate aligned with the ship, with enough tilt to also read from orbit.
		// Choose a side once. Crossing the gate's tangent should not flip its filaments.
		const FVector Forward = GetActorForwardVector();
		if (!GateSide && Elapsed > 0.f) GateSide = FVector::DotProduct(ToEye, Forward) < 0. ? -1 : 1;
		const FVector Axis = Forward * (.85 * GateSide) + ToEye * .58;
		RingMesh->SetWorldRotation(FRotationMatrix::MakeFromZ(Axis).ToQuat());
		const float Aperture = FMath::SmoothStep(0.f, .27f, T) * (1.f - FMath::SmoothStep(.52f, 1.f, T));
		const float Diameter = (5.f + 37.f * Aperture) * BaseScale;
		RingMesh->SetRelativeScale3D(FVector(Diameter, Diameter, 1.f));
		FlashLight->SetIntensity(PeakIntensity * Aperture);
		if (Ring) Ring->SetScalarParameterValue(TEXT("Intensity"), Aperture * (1.75f - T));
	}
	else
	{
		// Roll each volume independently, while leaving its pressure front in world space.
		const FVector Up = Eye ? FRotationMatrix(Eye->GetCameraRotation()).GetUnitAxis(EAxis::Z) : FVector::ForwardVector;
		const FQuat Facing = FRotationMatrix::MakeFromZY(ToEye, Up).ToQuat();
		CoreMesh->SetWorldRotation(Facing * FQuat(FVector::UpVector, BlastRoll));
		if (auto* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("Life"), T);
		}
		const float Diameter = (5.f + 48.f * FMath::Sqrt(FMath::Min(1.f, T / .61f))) * BaseScale;
		RingMesh->SetRelativeScale3D(FVector(Diameter, Diameter, 1.f));
		RingMesh->SetVisibility(bRing && T < .61f);
        RingMesh->SetWorldRotation(FRotationMatrix::MakeFromZ(FMath::Lerp(FVector::UpVector,ToEye,.35)).ToQuat());
		if (Ring) Ring->SetScalarParameterValue(TEXT("Life"), T);
		FlashLight->SetIntensity(PeakIntensity * FMath::Square(1.f - FMath::Min(1.f, T * 1.9f)));
	}
}

static ASpaceEffectActor* SpawnEffectInternal(UWorld* World, const FVector& Location, const FRotator& Rotation,
                                              ESpaceEffectType Type, const FLinearColor& Color, float Scale, float Duration)
{
	if (!World) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASpaceEffectActor* Actor = World->SpawnActor<ASpaceEffectActor>(
		ASpaceEffectActor::StaticClass(), Location, Rotation, Params);
	if (Actor)
	{
		Actor->InitEffect(Type, Color, Scale, Duration);
	}
	return Actor;
}

void ASpaceEffectActor::WarpIn(AAIShip* Ship, float Delay)
{
	const float Scale = FMath::Clamp(Ship->GetShipLengthCm() / 1750.f, 0.9f, 4.f);
	ASpaceEffectActor* Gate = SpawnEffectInternal(Ship->GetWorld(), Ship->GetActorLocation(), FRotator::ZeroRotator,
		ESpaceEffectType::WarpFlash, FShipCatalog::FactionAccent(Ship->GetLivery()), Scale, 1.2f);
	if (!Gate) return;
	Gate->Arrival = Ship;
	Gate->NormalScale = Ship->HullMesh->GetRelativeScale3D();
	Gate->Elapsed = -Delay;
	Gate->SetLifeSpan(0.f);
	Gate->SetActorHiddenInGame(true);
	Gate->FlashLight->SetIntensity(0.f);
	Ship->bArriving = true;
	Ship->SetActorHiddenInGame(true);
	Ship->SetActorEnableCollision(false);
}

void ASpaceEffectActor::SpawnWarpFlash(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::WarpFlash, Color, Scale, 0.72f);
	UBattleAudio::Play(World, TEXT("WarpIn"), Location, 0.28f, 0.35f);
}

void ASpaceEffectActor::SpawnMuzzleFlash(UWorld* World, const FVector& Location, const FVector& Direction,
                                         const FLinearColor& Color, float Scale)
{
	if (World)
	{
		if (UBattleVFX* FX = World->GetSubsystem<UBattleVFX>()) FX->Muzzle(Location, Direction, Color, Scale);
	}
}

void ASpaceEffectActor::SpawnHitSpark(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	if (World)
	{
		if (UBattleVFX* FX = World->GetSubsystem<UBattleVFX>()) FX->Impact(Location, Color, Scale);
	}
}

void ASpaceEffectActor::SpawnShieldRipple(UWorld* World, const FVector& Location, const FLinearColor& Color,
                                            float Scale, AActor* ShieldOwner, AActor* DamageCauser)
{
	FVector Axis = DamageCauser ? DamageCauser->GetActorLocation() - Location : FVector(.53, .81, 0);
	if (Axis.IsNearlyZero() && DamageCauser) Axis = -DamageCauser->GetActorForwardVector();
	Axis = (Axis.GetSafeNormal2D() + FVector::UpVector * .32).GetSafeNormal();

	const auto* Ship = Cast<AAIShip>(ShieldOwner);
    const auto* Pilot = Cast<AFighterPawn>(ShieldOwner);
    const bool Collapse = (Ship && Ship->CurrentShield <= 0) || (Pilot && Pilot->CurrentShield <= 0);
    if (ShieldOwner)
    {
        // Coalesce repeated hits onto one active ripple per ship instead of stacking actors/lights.
		if (TWeakObjectPtr<ASpaceEffectActor>* Existing = ActiveShieldRipples.Find(ShieldOwner))
		{
			if (ASpaceEffectActor* Live = Existing->Get(); IsValid(Live))
			{
				Live->SetActorLocation(ShieldOwner->GetActorLocation());
				Live->RefreshShieldRipple(Color, Scale, Axis);
                if (auto* MID = Cast<UMaterialInstanceDynamic>(Live->CoreMesh->GetMaterial(0)))
                    MID->SetScalarParameterValue(TEXT("Collapse"),Collapse ? 1.f : 0.f);
				if (!Collapse) UBattleAudio::Play(World, TEXT("ShieldHit"), Location, 0.19f);
				return;
			}
			ActiveShieldRipples.Remove(ShieldOwner);
		}
		if (ActiveShieldRipples.Num() > 64)
		{
			for (auto It = ActiveShieldRipples.CreateIterator(); It; ++It)
			{
				if (!It.Key().IsValid() || !It.Value().IsValid()) It.RemoveCurrent();
			}
		}
	}

	ASpaceEffectActor* Ripple = nullptr;
	if (ShieldOwner && !Collapse)
	{
		// Ordinary hits light the cells around the contact point. See UBattleVFX::Strike.
		UBattleAudio::Play(World, TEXT("ShieldHit"), Location, 0.19f);
		return;
	}
	if (Ripple = SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::ShieldRipple,
	                                      Color, Scale, Collapse ? .30f : .44f); Ripple)
	{
		Ripple->ProtectedShip = ShieldOwner;
		if (ShieldOwner)
		{
			Ripple->AddTickPrerequisiteActor(ShieldOwner);
			ActiveShieldRipples.Add(ShieldOwner, Ripple);
		}
		if (auto* MID = Cast<UMaterialInstanceDynamic>(Ripple->CoreMesh->GetMaterial(0)))
		{
			MID->SetVectorParameterValue(TEXT("Contact"), FLinearColor(Axis));
            MID->SetScalarParameterValue(TEXT("Collapse"),Collapse ? 1.f : 0.f);
		}
	}
	if (Ripple) Ripple->FitShield();
	if (!Collapse) UBattleAudio::Play(World, TEXT("ShieldHit"), Location, 0.19f);
}

void ASpaceEffectActor::SpawnPickupRing(UWorld* World, FVector Location, FLinearColor Color)
{
    SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::PickupRing, Color, .75f, .68f);
}

// Fireball and sparks only. Rockets pop, fighters burst and large hulls burn on.
ASpaceEffectActor* ASpaceEffectActor::SpawnBlast(UWorld* World, const FVector& Location, float Scale)
{
	if (!World) return nullptr;
	const float Length = Scale < 1.2f ? .58f : Scale < 2.4f ? .90f : FMath::Min(1.35f + Scale * .12f, 2.1f);
	if (UBattleVFX* FX = World->GetSubsystem<UBattleVFX>())
	{
		FX->Impact(Location, FLinearColor(1.f, .21f, .013f), Scale, true);
	}
	return SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::ShipExplosion,
	                           FLinearColor(1.0f, 0.56f, 0.16f), Scale, Length);
}

void ASpaceEffectActor::SpawnSecondary(UWorld* World, const FVector& Location, float Scale)
{
	if (auto* Blast = SpawnBlast(World, Location, Scale)) Blast->bRing = false;
	UBattleAudio::Play(World, TEXT("Explosion"), Location, 0.16f, 0.10f);
}

void ASpaceEffectActor::SpawnExplosion(UWorld* World, const FVector& Location, float Scale)
{
	ASpaceEffectActor* Blast = SpawnBlast(World, Location, Scale);
	if (!Blast) return;
	if (Scale >= 2.4f)
	{
		Blast->Echoes = Scale >= 4.f ? 5 : 3;
		Blast->NextEcho = .10f;
	}

	if (AFighterPawn* P = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0)))
	{
		const float Dist = FVector::Dist2D(P->GetActorLocation(), Location);
		const float Proximity = FMath::Clamp(1.f - Dist / 45000.f, 0.14f, 1.f);
		if (Dist < 28000.f)
		{
			// Blasts push the view away. Only close, heavy ones also rattle it.
			P->AddCameraKick(P->GetActorLocation() - Location, FMath::Clamp(Scale * Proximity * 190.f, 50.f, 700.f));
			if (Scale * Proximity > 1.6f) P->AddCameraShake(Scale * Proximity * 70.f);
		}
	}
	// Four sizes, matching the length of the fireball.
	const TCHAR* Cue = Scale < .94f ? TEXT("Pop") : Scale < 2.4f ? TEXT("Explosion") : Scale < 4.f ? TEXT("Detonation") : TEXT("CapitalBlast");
	UBattleAudio::Play(World, Cue, Location, FMath::Clamp(Scale * 0.17f, 0.24f, 0.56f), 0.11f);
}
