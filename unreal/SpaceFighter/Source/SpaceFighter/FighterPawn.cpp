#include "FighterPawn.h"

#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "SpaceFighterGameMode.h"
#include "UObject/ConstructorHelpers.h"

AFighterPawn::AFighterPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessPlayer = EAutoReceiveInput::Player0;

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetNotifyRigidBodyCollision(true);
	RootComponent = HullMesh;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> KestrelAsset(
		TEXT("/Game/Generated/Ships/Terran_Kestrel/SM_Terran_Kestrel/StaticMeshes/SM_Terran_Kestrel.SM_Terran_Kestrel"));
	if (KestrelAsset.Succeeded())
	{
		HullMesh->SetStaticMesh(KestrelAsset.Object);
	}

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(HullMesh);
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 6.f;
	CameraBoom->TargetArmLength = 14000.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;

	InitializeFleetRoster();
}

void AFighterPawn::InitializeFleetRoster()
{
	FleetPaths = {
		TEXT("/Game/Generated/Ships/Terran_Kestrel/SM_Terran_Kestrel/StaticMeshes/SM_Terran_Kestrel.SM_Terran_Kestrel"),
		TEXT("/Game/Generated/Ships/Terran_Hornet/SM_Terran_Hornet/StaticMeshes/SM_Terran_Hornet.SM_Terran_Hornet"),
		TEXT("/Game/Generated/Ships/Terran_Petrel/SM_Terran_Petrel/StaticMeshes/SM_Terran_Petrel.SM_Terran_Petrel"),
		TEXT("/Game/Generated/Ships/Terran_Dart/SM_Terran_Dart/StaticMeshes/SM_Terran_Dart.SM_Terran_Dart"),
		TEXT("/Game/Generated/Ships/Terran_Corsair/SM_Terran_Corsair/StaticMeshes/SM_Terran_Corsair.SM_Terran_Corsair"),
		TEXT("/Game/Generated/Ships/Terran_Anvil/SM_Terran_Anvil/StaticMeshes/SM_Terran_Anvil.SM_Terran_Anvil"),
		TEXT("/Game/Generated/Ships/Terran_Bulwark/SM_Terran_Bulwark/StaticMeshes/SM_Terran_Bulwark.SM_Terran_Bulwark"),
		TEXT("/Game/Generated/Ships/Terran_Atlas/SM_Terran_Atlas/StaticMeshes/SM_Terran_Atlas.SM_Terran_Atlas"),
		TEXT("/Game/Generated/Ships/Terran_Halberd/SM_Terran_Halberd/StaticMeshes/SM_Terran_Halberd.SM_Terran_Halberd"),
		TEXT("/Game/Generated/Ships/Terran_Lancer/SM_Terran_Lancer/StaticMeshes/SM_Terran_Lancer.SM_Terran_Lancer"),
		TEXT("/Game/Generated/Ships/Terran_Bastion/SM_Terran_Bastion/StaticMeshes/SM_Terran_Bastion.SM_Terran_Bastion"),
		TEXT("/Game/Generated/Ships/Terran_Haven/SM_Terran_Haven/StaticMeshes/SM_Terran_Haven.SM_Terran_Haven"),
		TEXT("/Game/Generated/Ships/Katuri_Mite/SM_Katuri_Mite/StaticMeshes/SM_Katuri_Mite.SM_Katuri_Mite"),
		TEXT("/Game/Generated/Ships/Katuri_Nymph/SM_Katuri_Nymph/StaticMeshes/SM_Katuri_Nymph.SM_Katuri_Nymph"),
		TEXT("/Game/Generated/Ships/Katuri_Wasp/SM_Katuri_Wasp/StaticMeshes/SM_Katuri_Wasp.SM_Katuri_Wasp"),
		TEXT("/Game/Generated/Ships/Katuri_Vesper/SM_Katuri_Vesper/StaticMeshes/SM_Katuri_Vesper.SM_Katuri_Vesper"),
		TEXT("/Game/Generated/Ships/Katuri_Scarab/SM_Katuri_Scarab/StaticMeshes/SM_Katuri_Scarab.SM_Katuri_Scarab"),
		TEXT("/Game/Generated/Ships/Katuri_Talon/SM_Katuri_Talon/StaticMeshes/SM_Katuri_Talon.SM_Katuri_Talon"),
		TEXT("/Game/Generated/Ships/Katuri_Sickle/SM_Katuri_Sickle/StaticMeshes/SM_Katuri_Sickle.SM_Katuri_Sickle"),
		TEXT("/Game/Generated/Ships/Katuri_Manta/SM_Katuri_Manta/StaticMeshes/SM_Katuri_Manta.SM_Katuri_Manta"),
		TEXT("/Game/Generated/Ships/Katuri_Nautilus/SM_Katuri_Nautilus/StaticMeshes/SM_Katuri_Nautilus.SM_Katuri_Nautilus"),
		TEXT("/Game/Generated/Ships/Katuri_Calyx/SM_Katuri_Calyx/StaticMeshes/SM_Katuri_Calyx.SM_Katuri_Calyx"),
		TEXT("/Game/Generated/Ships/Katuri_Chrysalis/SM_Katuri_Chrysalis/StaticMeshes/SM_Katuri_Chrysalis.SM_Katuri_Chrysalis"),
	};
}

void AFighterPawn::BeginPlay()
{
	Super::BeginPlay();
	InitialZ = GetActorLocation().Z;
	RebuildSocketAttachments();
	ApplyFlightModeCamera();
}

FString AFighterPawn::GetCurrentShipName() const
{
	if (!HullMesh || !HullMesh->GetStaticMesh())
	{
		return TEXT("Unknown");
	}
	FString Name = HullMesh->GetStaticMesh()->GetName();
	Name.RemoveFromStart(TEXT("SM_"));
	Name.ReplaceInline(TEXT("_"), TEXT(" "));
	return Name;
}

void AFighterPawn::ApplyFlightModeCamera()
{
	if (!CameraBoom)
	{
		return;
	}

	if (FlightMode == EFlightMode::Overhead2D)
	{
		CameraBoom->bInheritPitch = false;
		CameraBoom->bInheritYaw = false;
		CameraBoom->bInheritRoll = false;
		CameraBoom->SetWorldRotation(FRotator(-89.f, 0.f, 0.f));
		CameraBoom->TargetArmLength = FMath::Max(12500.f, ShipLengthCm * 7.5f);
		CameraBoom->bEnableCameraLag = true;
		CameraBoom->CameraLagSpeed = 7.f;

		FRotator R = GetActorRotation();
		SetActorRotation(FRotator(0.f, R.Yaw, 0.f));
		FVector Loc = GetActorLocation();
		Loc.Z = InitialZ;
		SetActorLocation(Loc);
		Velocity.Z = 0.f;
	}
	else
	{
		CameraBoom->bInheritPitch = true;
		CameraBoom->bInheritYaw = true;
		CameraBoom->bInheritRoll = true;
		CameraBoom->SetRelativeRotation(FRotator(-14.f, 0.f, 0.f));
		CameraBoom->TargetArmLength = FMath::Max(2600.f, ShipLengthCm * 2.15f);
		CameraBoom->bEnableCameraLag = true;
		CameraBoom->CameraLagSpeed = 9.f;
		VisualBank = 0.f;
	}
}

void AFighterPawn::ToggleFlightMode()
{
	FlightMode = (FlightMode == EFlightMode::Overhead2D) ? EFlightMode::Chase3D : EFlightMode::Overhead2D;
	ApplyFlightModeCamera();
}

void AFighterPawn::ResetFlightState(const FTransform& ResetTransform)
{
	SetActorTransform(ResetTransform, false, nullptr, ETeleportType::ResetPhysics);
	InitialZ = ResetTransform.GetLocation().Z;
	Velocity = FVector::ZeroVector;
	VisualBank = 0.f;
	CurrentThrottle = 0.f;
	FireTimer = 0.f;
	ApplyFlightModeCamera();
}

void AFighterPawn::CycleShip(int32 Direction)
{
	if (FleetPaths.Num() == 0)
	{
		return;
	}
	const int32 NextIndex = (CurrentShipIndex + Direction + FleetPaths.Num()) % FleetPaths.Num();
	if (UStaticMesh* NewMesh = LoadObject<UStaticMesh>(nullptr, *FleetPaths[NextIndex]))
	{
		CurrentShipIndex = NextIndex;
		HullMesh->SetStaticMesh(NewMesh);
		RebuildSocketAttachments();
		ApplyFlightModeCamera();
	}
}

void AFighterPawn::RebuildSocketAttachments()
{
	for (FEngineAttachment& Att : EngineAttachments)
	{
		if (Att.Plume)
		{
			Att.Plume->DestroyComponent();
		}
		if (Att.Light)
		{
			Att.Light->DestroyComponent();
		}
	}
	EngineAttachments.Empty();
	WeaponSockets.Empty();
	EngineSockets.Empty();

	if (!HullMesh || !HullMesh->GetStaticMesh())
	{
		return;
	}

	ShipLengthCm = FMath::Max(800.f, static_cast<float>(HullMesh->GetStaticMesh()->GetBoundingBox().GetSize().X));
	const float BaseScale = FMath::Clamp(ShipLengthCm / 1400.f, 0.55f, 7.f);
	const bool bKaturi = HullMesh->GetStaticMesh()->GetName().Contains(TEXT("Katuri"));
	const FLinearColor ExhaustColor = bKaturi
		? FLinearColor(0.24f, 0.96f, 0.88f)
		: FLinearColor(1.0f, 0.56f, 0.22f);

	UStaticMesh* ConeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UMaterialInterface* BasicMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

	for (const FName SocketName : HullMesh->GetAllSocketNames())
	{
		const FString Label = SocketName.ToString();
		if (Label.StartsWith(TEXT("Weapon_")))
		{
			WeaponSockets.Add(SocketName);
		}
		else if (Label.StartsWith(TEXT("Engine_")))
		{
			EngineSockets.Add(SocketName);
			if (!ConeMesh || !BasicMat)
			{
				continue;
			}
			UStaticMeshComponent* Plume = NewObject<UStaticMeshComponent>(this);
			Plume->SetStaticMesh(ConeMesh);
			Plume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Plume->SetCastShadow(false);
			Plume->SetupAttachment(HullMesh, SocketName);
			Plume->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
			Plume->SetRelativeLocation(FVector(140.f * BaseScale, 0.f, 0.f));
			Plume->SetRelativeScale3D(FVector(1.0f * BaseScale, 1.0f * BaseScale, 2.8f * BaseScale));
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(BasicMat, Plume);
			MID->SetVectorParameterValue(TEXT("Color"), ExhaustColor * 4.5f);
			Plume->SetMaterial(0, MID);
			Plume->RegisterComponent();

			UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
			Light->SetLightColor(ExhaustColor);
			Light->SetIntensity(4000.f * BaseScale);
			Light->SetAttenuationRadius(1500.f * BaseScale);
			Light->SetCastShadows(false);
			Light->SetupAttachment(HullMesh, SocketName);
			Light->SetRelativeLocation(FVector(110.f * BaseScale, 0.f, 0.f));
			Light->RegisterComponent();

			FEngineAttachment Att;
			Att.SocketName = SocketName;
			Att.Plume = Plume;
			Att.Light = Light;
			Att.BaseScale = BaseScale;
			EngineAttachments.Add(Att);
		}
	}
}

void AFighterPawn::UpdateExhaustVisuals(float Throttle)
{
	const float Pulse = 0.92f + 0.08f * FMath::Sin(GetWorld()->GetTimeSeconds() * 26.f);
	const float Factor = FMath::Lerp(0.45f, 1.65f, FMath::Clamp(Throttle, 0.f, 1.f)) * Pulse;
	for (FEngineAttachment& Att : EngineAttachments)
	{
		if (Att.Plume)
		{
			const float Len = 2.4f * Att.BaseScale * Factor;
			Att.Plume->SetRelativeLocation(FVector(55.f * Len, 0.f, 0.f));
			Att.Plume->SetRelativeScale3D(FVector(0.9f * Att.BaseScale, 0.9f * Att.BaseScale, Len));
		}
		if (Att.Light)
		{
			Att.Light->SetIntensity(3500.f * Att.BaseScale * Factor);
		}
	}
}

void AFighterPawn::FireWeapons()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	const bool bKaturi = HullMesh && HullMesh->GetStaticMesh()
		&& HullMesh->GetStaticMesh()->GetName().Contains(TEXT("Katuri"));
	const FLinearColor BoltColor = bKaturi
		? FLinearColor(0.28f, 0.98f, 0.86f)
		: FLinearColor(0.45f, 0.9f, 1.0f);

	auto SpawnFrom = [this, World, BoltColor](const FVector& Origin, const FVector& Dir)
	{
		const FVector SpawnLoc = Origin + Dir * 140.f;
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.Instigator = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AFighterProjectile* Bolt = World->SpawnActor<AFighterProjectile>(
			AFighterProjectile::StaticClass(), SpawnLoc, Dir.Rotation(), Params))
		{
			const FVector BoltVel = Dir * ProjectileSpeed + Velocity * 0.45f;
			Bolt->InitProjectile(this, BoltVel, BoltColor);
		}
	};

	if (WeaponSockets.Num() > 0)
	{
		for (const FName SocketName : WeaponSockets)
		{
			const FTransform SockXform = HullMesh->GetSocketTransform(SocketName, RTS_World);
			const FVector Dir = SockXform.GetUnitAxis(EAxis::X).GetSafeNormal();
			SpawnFrom(SockXform.GetLocation(), Dir);
		}
	}
	else
	{
		const FVector Dir = GetActorForwardVector();
		SpawnFrom(GetActorLocation() + Dir * (ShipLengthCm * 0.56f), Dir);
	}
}

void AFighterPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Dt = FMath::Min(DeltaTime, 0.05f);
	FireTimer = FMath::Max(0.f, FireTimer - Dt);

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	if (PC->WasInputKeyJustPressed(EKeys::C) || PC->WasInputKeyJustPressed(EKeys::Tab))
	{
		ToggleFlightMode();
	}
	if (PC->WasInputKeyJustPressed(EKeys::R))
	{
		if (ASpaceFighterGameMode* GM = GetWorld()->GetAuthGameMode<ASpaceFighterGameMode>())
		{
			GM->ResetArena();
		}
		return;
	}
	if (PC->WasInputKeyJustPressed(EKeys::LeftBracket))
	{
		CycleShip(-1);
	}
	if (PC->WasInputKeyJustPressed(EKeys::RightBracket))
	{
		CycleShip(1);
	}

	const bool bThrust = PC->IsInputKeyDown(EKeys::W)
		|| (FlightMode == EFlightMode::Overhead2D && PC->IsInputKeyDown(EKeys::Up));
	const bool bBrake = PC->IsInputKeyDown(EKeys::S)
		|| (FlightMode == EFlightMode::Overhead2D && PC->IsInputKeyDown(EKeys::Down));

	float YawInput = 0.f;
	float PitchInput = 0.f;
	float RollInput = 0.f;

	if (PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right))
	{
		YawInput += 1.f;
	}
	if (PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left))
	{
		YawInput -= 1.f;
	}

	if (FlightMode == EFlightMode::Chase3D)
	{
		if (PC->IsInputKeyDown(EKeys::Up))
		{
			PitchInput += 1.f;
		}
		if (PC->IsInputKeyDown(EKeys::Down))
		{
			PitchInput -= 1.f;
		}
		if (PC->IsInputKeyDown(EKeys::E))
		{
			RollInput += 1.f;
		}
		if (PC->IsInputKeyDown(EKeys::Q))
		{
			RollInput -= 1.f;
		}
		float MouseX = 0.f, MouseY = 0.f;
		PC->GetInputMouseDelta(MouseX, MouseY);
		YawInput = FMath::Clamp(YawInput + MouseX * 0.4f, -2.5f, 2.5f);
		PitchInput = FMath::Clamp(PitchInput + MouseY * 0.4f, -2.5f, 2.5f);

		const FRotator DeltaRot(PitchInput * PitchRateDeg * Dt,
		                        YawInput * YawRateDeg * Dt,
		                        RollInput * RollRateDeg * Dt);
		AddActorLocalRotation(DeltaRot);
	}
	else
	{
		AddActorWorldRotation(FRotator(0.f, YawInput * YawRateDeg * Dt, 0.f));
		const float TargetBank = YawInput * 22.f;
		VisualBank = FMath::FInterpTo(VisualBank, TargetBank, Dt, 6.f);
		FRotator Cur = GetActorRotation();
		Cur.Pitch = 0.f;
		Cur.Roll = VisualBank;
		SetActorRotation(Cur);
	}

	const float TargetThrottle = bThrust ? 1.f : (bBrake ? 0.1f : 0.35f);
	CurrentThrottle = FMath::FInterpTo(CurrentThrottle, TargetThrottle, Dt, 8.f);

	if (bThrust)
	{
		Velocity += GetActorForwardVector() * (ThrustAcceleration * Dt);
	}
	const float Drag = bBrake ? BrakeDeceleration : PassiveDrag;
	Velocity *= FMath::Exp(-Drag * Dt);

	if (Velocity.SizeSquared() > FMath::Square(MaxSpeed))
	{
		Velocity = Velocity.GetSafeNormal() * MaxSpeed;
	}

	if (FlightMode == EFlightMode::Overhead2D)
	{
		Velocity.Z = 0.f;
	}

	FHitResult MoveHit;
	AddActorWorldOffset(Velocity * Dt, true, &MoveHit);
	if (MoveHit.bBlockingHit)
	{
		Velocity = FVector::VectorPlaneProject(Velocity, MoveHit.Normal) * 0.5f;
	}

	if (FlightMode == EFlightMode::Overhead2D)
	{
		FVector Loc = GetActorLocation();
		if (!FMath::IsNearlyEqual(Loc.Z, InitialZ, 0.1f))
		{
			Loc.Z = InitialZ;
			SetActorLocation(Loc);
		}
	}

	UpdateExhaustVisuals(CurrentThrottle);

	const bool bFire = PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::LeftMouseButton);
	if (bFire && FireTimer <= 0.f)
	{
		FireWeapons();
		FireTimer = FireCooldown;
	}
}
