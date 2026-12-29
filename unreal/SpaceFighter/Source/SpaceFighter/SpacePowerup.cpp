#include "SpacePowerup.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "MissionOneDirector.h"
#include "Sound/SoundBase.h"
#include "SpaceEffectActor.h"
#include "UObject/ConstructorHelpers.h"

ASpacePowerup::ASpacePowerup()
{
	PrimaryActorTick.bCanEverTick = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	CoreMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CoreMesh"));
	CoreMesh->SetupAttachment(RootComponent);
	CoreMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CoreMesh->SetCastShadow(false);

	RingMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RingMesh"));
	RingMesh->SetupAttachment(RootComponent);
	RingMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	RingMesh->SetCastShadow(false);

	GlowLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GlowLight"));
	GlowLight->SetupAttachment(RootComponent);
	GlowLight->SetCastShadows(false);
	GlowLight->SetIntensity(24000.f);
	GlowLight->SetAttenuationRadius(3400.f);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereAsset.Succeeded())
	{
		SphereMesh = SphereAsset.Object;
		CoreMesh->SetStaticMesh(SphereAsset.Object);
	}
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylAsset(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (CylAsset.Succeeded())
	{
		CylinderMesh = CylAsset.Object;
		RingMesh->SetStaticMesh(CylAsset.Object);
	}
}

FLinearColor ASpacePowerup::ColorForType(EPowerupType Type)
{
	switch (Type)
	{
	case EPowerupType::ShieldBoost: return FLinearColor(0.14f, 1.0f, 0.56f);
	case EPowerupType::BeamWeapon:  return FLinearColor(0.24f, 0.78f, 1.0f);
	case EPowerupType::BoltWeapon:  return FLinearColor(1.0f, 0.86f, 0.18f);
	case EPowerupType::Rockets:     return FLinearColor(1.0f, 0.34f, 0.10f);
	case EPowerupType::DoubleFire:  return FLinearColor(1.0f, 0.22f, 0.92f);
	default:                        return FLinearColor::White;
	}
}

FString ASpacePowerup::LabelForType(EPowerupType Type)
{
	switch (Type)
	{
	case EPowerupType::ShieldBoost: return TEXT("SHIELD BOOST +35%");
	case EPowerupType::BeamWeapon:  return TEXT("BEAM WEAPON +20");
	case EPowerupType::BoltWeapon:  return TEXT("BOLT WEAPON +20");
	case EPowerupType::Rockets:     return TEXT("ROCKETS +20");
	case EPowerupType::DoubleFire:  return TEXT("DOUBLE FIRE (20s)");
	default:                        return TEXT("POWERUP");
	}
}

ASpacePowerup* ASpacePowerup::SpawnPowerup(UWorld* World, const FVector& Location,
                                           EPowerupType InType, const FVector& VictimVelocity)
{
	if (!World) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASpacePowerup* Pickup = World->SpawnActor<ASpacePowerup>(
		ASpacePowerup::StaticClass(), FVector(Location.X, Location.Y, 0.f), FRotator::ZeroRotator, Params);
	if (Pickup)
	{
		Pickup->InitPowerup(InType, VictimVelocity);
	}
	return Pickup;
}

void ASpacePowerup::InitPowerup(EPowerupType InType, const FVector& VictimVelocity)
{
	PowerupType = InType;
	Age = 0.f;

	// RS2 oSpaceship 906: pickup drifts at 30% of destroyed ship's velocity (with gentle fallback drift).
	FVector Vel(VictimVelocity.X * 0.30f, VictimVelocity.Y * 0.30f, 0.f);
	if (Vel.Size2D() < 260.f)
	{
		const float Angle = FMath::FRandRange(0.f, 2.f * PI);
		Vel = FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.f) * 340.f;
	}
	DriftVelocity = Vel.GetClampedToMaxSize(1100.f);

	const FLinearColor Color = ColorForType(PowerupType);
	CoreMesh->SetRelativeScale3D(FVector(5.2f, 5.2f, 5.2f));
	RingMesh->SetRelativeScale3D(FVector(8.6f, 8.6f, 0.45f));

	if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_PlasmaBolt.M_PlasmaBolt")))
	{
		UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(Mat, CoreMesh);
		CoreMID->SetVectorParameterValue(TEXT("BoltColor"), Color);
		CoreMesh->SetMaterial(0, CoreMID);

		UMaterialInstanceDynamic* RingMID = UMaterialInstanceDynamic::Create(Mat, RingMesh);
		RingMID->SetVectorParameterValue(TEXT("BoltColor"), FLinearColor::LerpUsingHSV(Color, FLinearColor::White, 0.45f));
		RingMesh->SetMaterial(0, RingMID);
	}
	if (GlowLight)
	{
		GlowLight->SetLightColor(Color);
	}
}

void ASpacePowerup::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Dt = FMath::Min(DeltaTime, 0.05f);
	Age += Dt;
	if (Age >= MaxLifetime)
	{
		Destroy();
		return;
	}

	// Drift and bounce off sector boundaries (RS2 oPowerup 52-71).
	FVector Loc = GetActorLocation() + DriftVelocity * Dt;
	Loc.Z = 0.f;
	constexpr float Bound = 52000.f;
	if (Loc.X < -Bound) { Loc.X = -Bound; DriftVelocity.X = FMath::Abs(DriftVelocity.X); }
	else if (Loc.X > Bound) { Loc.X = Bound; DriftVelocity.X = -FMath::Abs(DriftVelocity.X); }
	if (Loc.Y < -Bound) { Loc.Y = -Bound; DriftVelocity.Y = FMath::Abs(DriftVelocity.Y); }
	else if (Loc.Y > Bound) { Loc.Y = Bound; DriftVelocity.Y = -FMath::Abs(DriftVelocity.Y); }
	SetActorLocation(Loc);

	// Pulse and spin for strong 2.5D readability; blink during final 4 seconds before expiry.
	const float Pulse = 1.0f + 0.16f * FMath::Sin(Age * 7.5f);
	const bool bVisible = (Age < MaxLifetime - 4.f) || (FMath::Fmod(Age, 0.24f) < 0.14f);
	CoreMesh->SetVisibility(bVisible);
	RingMesh->SetVisibility(bVisible);
	CoreMesh->SetRelativeScale3D(FVector(5.2f * Pulse));
	RingMesh->SetRelativeScale3D(FVector(8.8f * Pulse, 8.8f * Pulse, 0.45f));
	RingMesh->AddLocalRotation(FRotator(35.f * Dt, 110.f * Dt, 55.f * Dt));

	if (AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		if (!Player->bDestroyed && !Player->IsInCutscene() &&
		    FVector::Dist2D(Loc, Player->GetActorLocation()) <= 1850.f)
		{
			Player->ApplyPowerup(PowerupType);
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				It->AddPickupScore(500);
			}
			ASpaceEffectActor::SpawnHitSpark(GetWorld(), Loc, ColorForType(PowerupType), 2.1f);
			if (USoundBase* Sfx = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_TargetLock.SFX_TargetLock")))
			{
				UGameplayStatics::PlaySound2D(GetWorld(), Sfx, 0.45f, 1.32f);
			}
			Destroy();
		}
	}
}
