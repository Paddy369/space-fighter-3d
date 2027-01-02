#include "SpacePowerup.h"

#include "Camera/PlayerCameraManager.h"
#include "CombatRegistry.h"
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
#include "BattleAudio.h"
#include "SolidRocks.h"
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

	GlowLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("GlowLight"));
	GlowLight->SetupAttachment(RootComponent);
	GlowLight->SetCastShadows(false);
	GlowLight->SetIntensity(23000.f);
	GlowLight->SetAttenuationRadius(4500.f);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded()) CoreMesh->SetStaticMesh(Plane.Object);
}

FLinearColor ASpacePowerup::ColorForType(EPowerupType Type)
{
	switch (Type)
	{
	case EPowerupType::ShieldBoost: return FLinearColor(0.10f, 1.0f, 0.58f);
	case EPowerupType::BeamWeapon:  return FLinearColor(0.37f, 0.28f, 1.0f);
	case EPowerupType::BoltWeapon:  return FLinearColor(1.0f, 0.88f, 0.14f);
	case EPowerupType::Rockets:     return FLinearColor(1.0f, 0.30f, 0.08f);
	case EPowerupType::DoubleFire:  return FLinearColor(1.0f, 0.18f, 0.96f);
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

	FVector Vel(VictimVelocity.X * 0.30f, VictimVelocity.Y * 0.30f, 0.f);
	if (Vel.Size2D() < 260.f)
	{
		const float Angle = FMath::FRandRange(0.f, 2.f * PI);
		Vel = FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.f) * 340.f;
	}
	DriftVelocity = Vel.GetClampedToMaxSize(1100.f);

	const FLinearColor Color = ColorForType(PowerupType);
	CoreMesh->SetRelativeScale3D(FVector(15.f, 15.f, 1.f));
	if (auto* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_Pickup.M_Pickup")))
	{
		auto* MID = CoreMesh->CreateDynamicMaterialInstance(0, Material);
		MID->SetVectorParameterValue(TEXT("Tint"), Color);
		MID->SetScalarParameterValue(TEXT("Icon"), static_cast<float>(PowerupType));
	}
	GlowLight->SetLightColor(Color);
}

void ASpacePowerup::BeginPlay()
{
	Super::BeginPlay();
	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->RegisterPowerup(this);
	}
}

void ASpacePowerup::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		Reg->UnregisterPowerup(this);
	}
	Super::EndPlay(EndPlayReason);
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

	FVector Loc = GetActorLocation() + DriftVelocity * Dt;
	Loc.Z = 0.f;
	constexpr float Bound = 95000.f;
	if (Loc.X < -Bound) { Loc.X = -Bound; DriftVelocity.X = FMath::Abs(DriftVelocity.X); }
	else if (Loc.X > Bound) { Loc.X = Bound; DriftVelocity.X = -FMath::Abs(DriftVelocity.X); }
	if (Loc.Y < -Bound) { Loc.Y = -Bound; DriftVelocity.Y = FMath::Abs(DriftVelocity.Y); }
	else if (Loc.Y > Bound) { Loc.Y = Bound; DriftVelocity.Y = -FMath::Abs(DriftVelocity.Y); }

	AFighterPawn* Player = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	float Dist2DToPlayer = TNumericLimits<float>::Max();
	if (Player && !Player->bDestroyed && !Player->IsInCutscene())
	{
		const FVector PlayerLoc = Player->GetActorLocation();
		Dist2DToPlayer = FVector::Dist2D(Loc, PlayerLoc);
		// Gentle magnetic pull when flying close, working across full R/F altitude range.
		if (Dist2DToPlayer < 3200.f && Dist2DToPlayer > 10.f && FMath::Abs(PlayerLoc.Z - Loc.Z) <= 4200.f)
		{
			const FVector PullDir = FVector(PlayerLoc.X - Loc.X, PlayerLoc.Y - Loc.Y, 0.f).GetSafeNormal();
			Loc += PullDir * (2600.f * Dt);
			Dist2DToPlayer = FVector::Dist2D(Loc, PlayerLoc);
		}
	}
	Loc = SolidRocks::FindClear(GetWorld(), Loc, 700.); // Never out of reach inside a rock.
	SetActorLocation(Loc);

	const bool bVisible = (Age < MaxLifetime - 4.f) || (FMath::Fmod(Age, 0.24f) < 0.14f);
	CoreMesh->SetVisibility(bVisible);
	GlowLight->SetVisibility(bVisible && Dist2DToPlayer < 26000.f);
	if (const auto* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		const FRotationMatrix View(Camera->GetCameraRotation());
		const FVector Normal = -View.GetUnitAxis(EAxis::X);
		CoreMesh->SetWorldRotation(FRotationMatrix::MakeFromZY(Normal, View.GetUnitAxis(EAxis::Z)).ToQuat());
		CoreMesh->SetRelativeLocation(FVector(0, 0, 116.f + 56.f * FMath::Sin(Age * 3.8f)));
	}

	if (Player && !Player->bDestroyed && !Player->IsInCutscene())
	{
		const FVector PlayerLoc = Player->GetActorLocation();
		if (Dist2DToPlayer <= 1850.f && FMath::Abs(PlayerLoc.Z - Loc.Z) <= 4200.f)
		{
			Player->ApplyPowerup(PowerupType);
            ASpaceEffectActor::SpawnPickupRing(GetWorld(),Player->GetActorLocation(),ColorForType(PowerupType));
			if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
			{
				It->AddPickupScore(500);
				It->AddFloat(Loc, LabelForType(PowerupType) + TEXT("  +500"), ColorForType(PowerupType));
			}
			ASpaceEffectActor::SpawnHitSpark(GetWorld(), Loc, ColorForType(PowerupType), 2.5f);
			UBattleAudio::PlayLocal(GetWorld(), TEXT("Pickup"), 0.26f);
			Destroy();
		}
	}
}
