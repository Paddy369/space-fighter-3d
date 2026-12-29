#include "SpaceEffectActor.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"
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
	BaseScale = FMath::Max(0.3f, InScale);
	Duration = FMath::Max(0.08f, InDuration);
	Elapsed = 0.f;

	FlashLight->SetLightColor(Color);

	if (EffectType == ESpaceEffectType::WarpFlash)
	{
		PeakIntensity = 180000.f * BaseScale;
		FlashLight->SetAttenuationRadius(15000.f * BaseScale);
		CoreMesh->SetVisibility(false);
		RingMesh->SetVisibility(true);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_WarpPortal.M_WarpPortal")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, RingMesh);
			MID->SetVectorParameterValue(TEXT("PortalColor"), Color);
			MID->SetScalarParameterValue(TEXT("RingPos"), 0.25f);
			MID->SetScalarParameterValue(TEXT("Intensity"), 1.0f);
			RingMesh->SetMaterial(0, MID);
		}
	}
	else if (EffectType == ESpaceEffectType::ShipExplosion)
	{
		PeakIntensity = 260000.f * BaseScale;
		FlashLight->SetAttenuationRadius(20000.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(true);
		if (UMaterialInterface* ExpMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ExplosionCore.M_ExplosionCore")))
		{
			UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(ExpMat, CoreMesh);
			CoreMID->SetScalarParameterValue(TEXT("Intensity"), 1.0f);
			CoreMesh->SetMaterial(0, CoreMID);
		}
		if (UMaterialInterface* RingMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_WarpPortal.M_WarpPortal")))
		{
			UMaterialInstanceDynamic* RingMID = UMaterialInstanceDynamic::Create(RingMat, RingMesh);
			RingMID->SetVectorParameterValue(TEXT("PortalColor"), FLinearColor(1.0f, 0.58f, 0.18f));
			RingMID->SetScalarParameterValue(TEXT("RingPos"), 0.30f);
			RingMID->SetScalarParameterValue(TEXT("Intensity"), 1.0f);
			RingMesh->SetMaterial(0, RingMID);
		}
	}
	else if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		PeakIntensity = 36000.f * BaseScale;
		FlashLight->SetAttenuationRadius(3200.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_ShieldHit.M_ShieldHit")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("ShieldColor"), Color);
			MID->SetScalarParameterValue(TEXT("Intensity"), 1.0f);
			CoreMesh->SetMaterial(0, MID);
		}
	}
	else
	{
		PeakIntensity = 42000.f * BaseScale;
		FlashLight->SetAttenuationRadius(3200.f * BaseScale);
		CoreMesh->SetVisibility(true);
		RingMesh->SetVisibility(false);
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
			MID->SetVectorParameterValue(TEXT("BoltColor"), Color);
			CoreMesh->SetMaterial(0, MID);
		}
	}

	FlashLight->SetIntensity(PeakIntensity);
	SetLifeSpan(Duration + 0.05f);
}

void ASpaceEffectActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Elapsed += DeltaTime;
	const float T = FMath::Clamp(Elapsed / Duration, 0.f, 1.f);
	const float Fade = FMath::Pow(1.f - T, 1.7f);

	FlashLight->SetIntensity(PeakIntensity * Fade);

	if (EffectType == ESpaceEffectType::WarpFlash)
	{
		const float S = FMath::Lerp(6.f, 24.f, FMath::Sqrt(T)) * BaseScale;
		RingMesh->SetRelativeScale3D(FVector(S, S, 1.f));
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(RingMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("RingPos"), FMath::Lerp(0.08f, 0.44f, T));
			MID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.4f);
		}
	}
	else if (EffectType == ESpaceEffectType::ShipExplosion)
	{
		const float CoreS = FMath::Lerp(3.f, 14.f, FMath::Sqrt(T)) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(CoreS));
		if (UMaterialInstanceDynamic* CoreMID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			CoreMID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.6f);
		}
		const float RingS = FMath::Lerp(6.f, 34.f, T) * BaseScale;
		RingMesh->SetRelativeScale3D(FVector(RingS, RingS, 1.f));
		if (UMaterialInstanceDynamic* RingMID = Cast<UMaterialInstanceDynamic>(RingMesh->GetMaterial(0)))
		{
			RingMID->SetScalarParameterValue(TEXT("RingPos"), FMath::Lerp(0.14f, 0.46f, T));
			RingMID->SetScalarParameterValue(TEXT("Intensity"), Fade * 1.25f);
		}
	}
	else if (EffectType == ESpaceEffectType::ShieldRipple)
	{
		const float S = FMath::Lerp(5.f, 14.f, T) * BaseScale;
		CoreMesh->SetRelativeScale3D(FVector(S));
		if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(CoreMesh->GetMaterial(0)))
		{
			MID->SetScalarParameterValue(TEXT("Intensity"), Fade);
		}
	}
	else
	{
		const float S = FMath::Lerp(1.2f, 4.2f, T) * BaseScale * (1.f - 0.2f * T);
		CoreMesh->SetRelativeScale3D(FVector(S));
	}
}

static ASpaceEffectActor* SpawnEffectInternal(UWorld* World, const FVector& Location, ESpaceEffectType Type,
                                              const FLinearColor& Color, float Scale, float Duration)
{
	if (!World) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASpaceEffectActor* Actor = World->SpawnActor<ASpaceEffectActor>(
		ASpaceEffectActor::StaticClass(), Location, FRotator::ZeroRotator, Params);
	if (Actor)
	{
		Actor->InitEffect(Type, Color, Scale, Duration);
	}
	return Actor;
}

void ASpaceEffectActor::SpawnWarpFlash(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, ESpaceEffectType::WarpFlash, Color, Scale, 0.68f);
	if (World)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_WarpIn.SFX_WarpIn")))
		{
			float Vol = 0.35f;
			if (const APawn* P = UGameplayStatics::GetPlayerPawn(World, 0))
			{
				Vol *= FMath::Clamp(1.f - FVector::Dist2D(P->GetActorLocation(), Location) / 65000.f, 0.15f, 1.f);
			}
			UGameplayStatics::PlaySound2D(World, Sfx, Vol);
		}
	}
}

void ASpaceEffectActor::SpawnHitSpark(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, ESpaceEffectType::HitSpark, Color, Scale, 0.16f);
}

void ASpaceEffectActor::SpawnShieldRipple(UWorld* World, const FVector& Location, const FLinearColor& Color, float Scale)
{
	SpawnEffectInternal(World, Location, ESpaceEffectType::ShieldRipple, Color, Scale, 0.26f);
	if (World)
	{
		if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_ShieldHit.SFX_ShieldHit")))
		{
			float Vol = 0.22f;
			if (const APawn* P = UGameplayStatics::GetPlayerPawn(World, 0))
			{
				Vol *= FMath::Clamp(1.f - FVector::Dist2D(P->GetActorLocation(), Location) / 45000.f, 0.1f, 1.f);
			}
			UGameplayStatics::PlaySound2D(World, Sfx, Vol);
		}
	}
}

void ASpaceEffectActor::SpawnExplosion(UWorld* World, const FVector& Location, float Scale)
{
	SpawnEffectInternal(World, Location, ESpaceEffectType::ShipExplosion, FLinearColor(1.0f, 0.50f, 0.16f), Scale, 1.05f);
	if (!World) return;

	// 5 glowing outward ember sparks for punchier plasma breakup.
	for (int32 i = 0; i < 5; ++i)
	{
		const float Angle = (2.f * PI * i) / 5.f + FMath::FRandRange(-0.35f, 0.35f);
		const float Dist = FMath::FRandRange(380.f, 920.f) * Scale;
		const FVector EmberPos = Location + FVector(FMath::Cos(Angle) * Dist, FMath::Sin(Angle) * Dist, FMath::FRandRange(-120.f, 220.f));
		SpawnEffectInternal(World, EmberPos, ESpaceEffectType::HitSpark,
		                    FLinearColor(1.0f, FMath::FRandRange(0.45f, 0.85f), 0.18f),
		                    Scale * FMath::FRandRange(0.55f, 0.95f), FMath::FRandRange(0.28f, 0.48f));
	}

	float Proximity = 0.35f;
	if (AFighterPawn* P = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(World, 0)))
	{
		const float Dist = FVector::Dist2D(P->GetActorLocation(), Location);
		Proximity = FMath::Clamp(1.f - Dist / 42000.f, 0.12f, 1.f);
		if (Dist < 26000.f)
		{
			P->AddCameraShake(FMath::Clamp(Scale * Proximity * 260.f, 60.f, 520.f));
		}
	}
	if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_Explosion.SFX_Explosion")))
	{
		UGameplayStatics::PlaySound2D(World, Sfx, 0.52f * Proximity);
	}
}
