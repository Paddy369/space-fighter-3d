#include "TargetShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "FlightCombat.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FighterPawn.h"
#include "Kismet/GameplayStatics.h"
#include "SpaceEffectActor.h"
#include "ShipCatalog.h"
#include "UObject/ConstructorHelpers.h"

ATargetShip::ATargetShip()
{
	PrimaryActorTick.bCanEverTick = true;

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetCollisionObjectType(ECC_GameTraceChannel2);
	HullMesh->SetCollisionResponseToChannel(ECC_GameTraceChannel3, ECR_Block);
	HullMesh->SetGenerateOverlapEvents(true);
	HullMesh->SetNotifyRigidBodyCollision(true);
	RootComponent = HullMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> VesperAsset(
		TEXT("/Game/Generated/Ships/Katuri_Vesper/SM_Katuri_Vesper/StaticMeshes/SM_Katuri_Vesper.SM_Katuri_Vesper"));
	if (VesperAsset.Succeeded())
	{
		HullMesh->SetStaticMesh(VesperAsset.Object);
	}

	HitFlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("HitFlashLight"));
	HitFlashLight->SetupAttachment(HullMesh);
	HitFlashLight->SetIntensity(0.f);
	HitFlashLight->SetAttenuationRadius(3600.f);
	HitFlashLight->SetLightColor(FLinearColor(1.0f, 0.45f, 0.25f));
	HitFlashLight->SetCastShadows(false);
}

void ATargetShip::BeginPlay()
{
	Super::BeginPlay();
	// Align target hull channel opposite the active player so all 28 hulls can hit it in FlightRange.
	EShipFaction TargetSide = EShipFaction::Katuri;
	if (const AFighterPawn* Pilot = Cast<AFighterPawn>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0)))
	{
		TargetSide = Pilot->GetFaction() == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	}
	SetTargetFaction(TargetSide);
	FShipCatalog::ApplyFinishes(HullMesh);
	InitialTransform = GetActorTransform();
	CurrentHealth = MaxHealth;
	bDestroyed = false;
	AttachEnginePlumes();
}

void ATargetShip::SetTargetFaction(EShipFaction OpposingFaction)
{
	TargetFaction = OpposingFaction;
	if (!HullMesh) return;
	HullMesh->SetCollisionObjectType(FlightCombat::HullChannel(TargetFaction));
	HullMesh->SetCollisionResponseToChannel(FlightCombat::HullChannel(EShipFaction::Katuri), ECR_Ignore);
	HullMesh->SetCollisionResponseToChannel(FlightCombat::HullChannel(EShipFaction::Terran), ECR_Ignore);
	HullMesh->SetCollisionResponseToChannel(FlightCombat::PlayerRoundChannel(), ECR_Block);
}

void ATargetShip::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (HitFlashTimer > 0.f)
	{
		HitFlashTimer = FMath::Max(0.f, HitFlashTimer - DeltaTime);
		if (HitFlashLight)
		{
			HitFlashLight->SetIntensity((HitFlashTimer / 0.16f) * 45000.f);
		}
	}
}

void ATargetShip::AttachEnginePlumes()
{
	if (!HullMesh || !HullMesh->GetStaticMesh()) return;
	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		const float Length = HullMesh->GetStaticMesh()->GetBoundingBox().GetSize().X;
		FX->AttachEngines(HullMesh, FLinearColor(0.02f, 0.82f, 1.f), FMath::Clamp(Length / 1600.f, 0.45f, 6.f));
	}
}

float ATargetShip::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                              AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || DamageAmount <= 0.f) return 0.f;

	CurrentHealth = FMath::Max(0.f, CurrentHealth - DamageAmount);
	UBattleAudio::Play(GetWorld(), TEXT("HullHit"), GetActorLocation(), 0.25f, 0.10f);
	HitFlashTimer = 0.16f;
	if (HitFlashLight) HitFlashLight->SetIntensity(45000.f);

	if (CurrentHealth <= 0.f)
	{
		bDestroyed = true;
		HullMesh->SetVisibility(false, true);
		HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SpawnDestructionBurst();
	}
	return Applied;
}

void ATargetShip::ResetTarget()
{
	SetActorTransform(InitialTransform, false, nullptr, ETeleportType::ResetPhysics);
	CurrentHealth = MaxHealth;
	bDestroyed = false;
	HitFlashTimer = 0.f;
	if (HitFlashLight) HitFlashLight->SetIntensity(0.f);
	if (HullMesh)
	{
		HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		SetTargetFaction(TargetFaction);
		HullMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		HullMesh->SetVisibility(true, true);
	}
}

void ATargetShip::SpawnDestructionBurst() const
{
	ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), 2.2f);
}
