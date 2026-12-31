#include "SpaceEffectActor.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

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
		PeakIntensity = 240000.f * BaseScale;
		FlashLight->SetAttenuationRadius(18000.f * BaseScale);
		CoreMesh->SetVisibility(false);
		if (UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* Flash = UMaterialInstanceDynamic::Create(Material, CoreMesh);
			Flash->SetVectorParameterValue(TEXT("BoltColor"), Color);
			Flash->SetScalarParameterValue(TEXT("Intensity"), 11.0f);
			CoreMesh->SetMaterial(0, Flash);
		}
		RingMesh->SetVisibility(true);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_WarpPortal.M_WarpPortal")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, RingMesh);
			MID->SetVectorParameterValue(TEXT("PortalColor"), Color);
			MID->SetScalarParameterValue(TEXT("RingPos"), 0.25f);
			MID->SetScalarParameterValue(TEXT("Intensity"), 1.35f);
			RingMesh->SetMaterial(0, MID);
		}
	}
	else if (EffectType == ESpaceEffectType::ShipExplosion)
	{
		PeakIntensity = 340000.f * BaseScale;
		FlashLight->SetAttenuationRadius(24000.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(true);
		if (UMaterialInterface* ExpMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ExplosionCore.M_ExplosionCore")))
		{
			UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(ExpMat, CoreMesh);
			CoreMID->SetScalarParameterValue(TEXT("Intensity"), 1.3f);
			CoreMesh->SetMaterial(0, CoreMID);
		}
		if (UMaterialInterface* RingMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ShockwaveRing.M_ShockwaveRing")))
		{
			UMaterialInstanceDynamic* RingMID = UMaterialInstanceDynamic::Create(RingMat, RingMesh);
			RingMID->SetVectorParameterValue(TEXT("RingColor"), FLinearColor(1.0f, 0.56f, 0.16f));
			RingMID->SetScalarParameterValue(TEXT("RingPos"), 0.22f);
			RingMID->SetScalarParameterValue(TEXT("Intensity"), 1.4f);
			RingMesh->SetMaterial(0, RingMID);
		}
	}
	else if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		PeakIntensity = 48000.f * BaseScale;
		FlashLight->SetAttenuationRadius(4200.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ShieldHit.M_ShieldHit")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("ShieldColor"), Color);
			MID->SetScalarParameterValue(TEXT("Intensity"), 1.25f);
			CoreMesh->SetMaterial(0, MID);
		}
	}
	else if (EffectType == ESpaceEffectType::MuzzleFlash)
	{
		PeakIntensity = 62000.f * BaseScale;
		FlashLight->SetAttenuationRadius(4000.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("BoltColor"), Color);
			MID->SetScalarParameterValue(TEXT("Intensity"), 13.0f);
			CoreMesh->SetMaterial(0, MID);
		}
	}
	else if (EffectType == ESpaceEffectType::DebrisSpark)
	{
		PeakIntensity = 0.f;
		FlashLight->SetIntensity(0.f);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("BoltColor"), Color);
			MID->SetScalarParameterValue(TEXT("Intensity"), 11.5f);
			CoreMesh->SetMaterial(0, MID);
		}
	}
	else
	{
		PeakIntensity = 58000.f * BaseScale;
		FlashLight->SetAttenuationRadius(4200.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("BoltColor"), Color);
			MID->SetScalarParameterValue(TEXT("Intensity"), 11.0f);
			CoreMesh->SetMaterial(0, MID);
		}
	}

	FlashLight->SetIntensity(PeakIntensity);
	SetLifeSpan(Duration + 0.08f);
}

void ASpaceEffectActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Elapsed += DeltaTime;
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
		Ship->HullMesh->SetRelativeScale3D(NormalScale * (0.32f + 0.68f * Reveal));
		if (Elapsed >= 0.28f && Ship->IsHidden()) Ship->SetActorHiddenInGame(false);
		if (Elapsed >= 0.95f)
		{
			Ship->HullMesh->SetRelativeScale3D(NormalScale);
			Ship->HullMesh->SetRelativeLocation(FVector::ZeroVector);
			Ship->bArriving = false;
			Ship->SetActorEnableCollision(true);
			Arrival.Reset();
		}
	}

	const float T = FMath::Clamp(Elapsed / Duration, 0.f, 1.f);
	const float Fade = FMath::Pow(1.f - T, 1.6f);

	if (PeakIntensity > 0.f)
	{
		FlashLight->SetIntensity(PeakIntensity * Fade);
	}

	if (EffectType == ESpaceEffectType::WarpFlash)
	{
		const float Aperture = FMath::SmoothStep(0.f, 0.27f, T) * (1.f - FMath::SmoothStep(0.52f, 1.f, T));
		const float Diameter = (5.f + 30.f * Aperture) * BaseScale;
		const float Burst = FMath::Max(0.f, 1.f - FMath::Abs(T - 0.26f) * 5.f);
		CoreMesh->SetVisibility(Burst > 0.f);
		CoreMesh->SetRelativeScale3D(FVector(4.5f, 30.f, 4.5f) * (0.01f + Burst * BaseScale));
		RingMesh->SetRelativeScale3D(FVector(Diameter * 0.60f, Diameter, 1.f));
		FlashLight->SetIntensity(PeakIntensity * Aperture);
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(RingMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("RingPos"), 0.36f);
			MID->SetScalarParameterValue(TEXT("Intensity"), Aperture * (2.1f - T));
		}
	}
	else if (EffectType == ESpaceEffectType::ShipExplosion)
	{
		const float CoreS = FMath::Lerp(3.8f, 16.5f, FMath::Sqrt(T)) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(CoreS));
		if (UMaterialInstanceDynamic* CoreMID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			CoreMID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.9f);
		}
		const float RingS = FMath::Lerp(7.f, 42.f, T) * BaseScale;
		RingMesh->SetRelativeScale3D(FVector(RingS, RingS, 1.f));
		if (UMaterialInstanceDynamic* RingMID = Cast<UMaterialInstanceDynamic>(RingMesh->GetMaterial(0)))
		{
			RingMID->SetScalarParameterValue(TEXT("RingPos"), FMath::Lerp(0.16f, 0.46f, T));
			RingMID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.55f);
		}
	}
	else if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		const float S = FMath::Lerp(5.8f, 15.5f, T) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(S));
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.4f);
		}
	}
	else if (EffectType == ESpaceEffectType::MuzzleFlash)
	{
		const float Len = FMath::Lerp(4.2f, 1.2f, T) * BaseScale;
		const float Wid = FMath::Lerp(1.6f, 0.35f, T) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(Len, Wid, Wid));
	}
	else if (EffectType == ESpaceEffectType::DebrisSpark)
	{
		AddActorWorldOffset(DebrisVelocity * DeltaTime);
		DebrisVelocity *= FMath::Exp(-1.8f * DeltaTime);
		const float Stretch = FMath::Lerp(3.2f, 0.55f, T) * BaseScale;
		const float Thin = FMath::Lerp(0.65f, 0.14f, T) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(Stretch, Thin, Thin));
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("Intensity"), Fade * 12.f);
		}
	}
	else
	{
		const float S = FMath::Lerp(1.4f, 4.8f, T) * BaseScale * (1.f - 0.18f * T);
		CoreMesh->SetRelativeScale3D(FVector(S));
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
		ESpaceEffectType::WarpFlash, FShipCatalog::FactionAccent(Ship->Faction), Scale, 1.2f);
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
	SpawnEffectInternal(World, Location, Direction.Rotation(), ESpaceEffectType::MuzzleFlash, Color, Scale, 0.085f);
}

void ASpaceEffectActor::SpawnHitSpark(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::HitSpark, Color, Scale, 0.16f);
	if (!World) return;
	for (int32 i = 0; i < 3; ++i)
	{
		const float Angle = FMath::FRandRange(0.f, 2.f * PI);
		const FVector Vel(FMath::Cos(Angle), FMath::Sin(Angle), FMath::FRandRange(-0.2f, 0.25f));
		if (ASpaceEffectActor* Spark = SpawnEffectInternal(World, Location, Vel.Rotation(),
			ESpaceEffectType::DebrisSpark, FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.35f),
			Scale * 0.68f, FMath::FRandRange(0.18f, 0.30f)))
		{
			Spark->DebrisVelocity = Vel.GetSafeNormal() * FMath::FRandRange(1800.f, 3800.f) * FMath::Clamp(Scale, 0.7f, 2.2f);
		}
	}
}

void ASpaceEffectActor::SpawnShieldRipple(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::ShieldRipple, Color, Scale, 0.30f);
	UBattleAudio::Play(World, TEXT("ShieldHit"), Location, 0.19f);
}

void ASpaceEffectActor::SpawnExplosion(UWorld* World, const FVector& Location, float Scale)
{
	SpawnEffectInternal(World, Location, FRotator::ZeroRotator, ESpaceEffectType::ShipExplosion,
	                    FLinearColor(1.0f, 0.56f, 0.16f), Scale, 1.15f);
	if (!World) return;

	// 12 flying ballistic glowing debris/spark streaks for explosive punch!
	const int32 SparkCount = FMath::Clamp(FMath::RoundToInt(9.f + Scale * 2.5f), 10, 16);
	for (int32 i = 0; i < SparkCount; ++i)
	{
		const float Angle = (2.f * PI * i) / SparkCount + FMath::FRandRange(-0.22f, 0.22f);
		const FVector Dir(FMath::Cos(Angle), FMath::Sin(Angle), FMath::FRandRange(-0.18f, 0.30f));
		const FLinearColor SparkCol = (i % 3 == 0)
			? FLinearColor(1.0f, 0.92f, 0.42f)
			: FLinearColor(1.0f, FMath::FRandRange(0.32f, 0.68f), 0.08f);
		if (ASpaceEffectActor* Spark = SpawnEffectInternal(World, Location, Dir.Rotation(),
			ESpaceEffectType::DebrisSpark, SparkCol,
			Scale * FMath::FRandRange(0.65f, 1.25f), FMath::FRandRange(0.38f, 0.82f)))
		{
			Spark->DebrisVelocity = Dir.GetSafeNormal() * FMath::FRandRange(2200.f, 6200.f) * FMath::Clamp(Scale, 0.7f, 2.8f);
		}
	}

	if (AFighterPawn* P = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0)))
	{
		const float Dist = FVector::Dist2D(P->GetActorLocation(), Location);
		const float Proximity = FMath::Clamp(1.f - Dist / 45000.f, 0.14f, 1.f);
		if (Dist < 28000.f)
		{
			P->AddCameraShake(FMath::Clamp(Scale * Proximity * 280.f, 70.f, 560.f));
		}
	}
	UBattleAudio::Play(World, Scale < 1.4f ? TEXT("Explosion") : TEXT("Detonation"), Location,
	                   FMath::Clamp(Scale * 0.17f, 0.24f, 0.52f), 0.16f);
}
