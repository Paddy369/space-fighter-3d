#include "FighterPawn.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterProjectile.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "MissionOneDirector.h"
#include "MissionOneGameMode.h"
#include "Sound/SoundBase.h"
#include "SpaceEffectActor.h"
#include "SpaceFighterGameMode.h"
#include "UObject/ConstructorHelpers.h"

AFighterPawn::AFighterPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessPlayer = EAutoReceiveInput::Player0;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	RootComponent = SceneRoot;

	EngineAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("EngineAudio"));
	BurnAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("BurnAudio"));
	for (UAudioComponent* Audio : {EngineAudio.Get(), BurnAudio.Get()})
	{
		Audio->SetupAttachment(SceneRoot);
		Audio->SetAutoActivate(false);
		Audio->bAllowSpatialization = false;
	}

	HullMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HullMesh"));
	HullMesh->SetupAttachment(SceneRoot);
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetNotifyRigidBodyCollision(true);

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(SceneRoot);
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 6.5f;
	CameraBoom->TargetArmLength = 15500.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;
	Camera->FieldOfView = 72.f;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeAsset(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (ConeAsset.Succeeded())
	{
		PlumeConeMesh = ConeAsset.Object;
	}
}

void AFighterPawn::BeginPlay()
{
	Super::BeginPlay();
	ApplyShipByKey(DefaultShipKey);
	if (GetWorld()->AllowAudioPlayback())
	{
		EngineAudio->SetSound(LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_Engine.SFX_Engine")));
		BurnAudio->SetSound(LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SFX_Afterburner.SFX_Afterburner")));
		EngineAudio->SetVolumeMultiplier(DriveGain);
		EngineAudio->FadeIn(0.65f);
	}
	CurrentShield = MaxShield;
	CurrentHull = MaxHull;
	CurrentBoost = MaxBoost;
	bDestroyed = false;

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->bShowMouseCursor = true;
		PC->DefaultMouseCursor = EMouseCursor::None;
		PC->CurrentMouseCursor = EMouseCursor::None;
		FInputModeGameAndUI Mode;
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockInFullscreen);
		Mode.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Mode);
	}
	ApplyCameraStyle();
}

void AFighterPawn::ApplyCameraStyle()
{
	if (!CameraBoom) return;
	if (APlayerCameraManager* Eye = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		Eye->SetGameCameraCutThisFrame();
	}

	if (CameraStyle == ECameraStyle::Tactical25D)
	{
		CameraBoom->bInheritPitch = false;
		CameraBoom->bInheritYaw = false;
		CameraBoom->bEnableCameraLag = false;
		CameraBoom->bInheritRoll = false;
		CameraBoom->bEnableCameraRotationLag = false;
		CameraBoom->SetRelativeRotation(FRotator(-66.f, 0.f, 0.f));
		CameraBoom->TargetArmLength = FMath::Max(40500.f, ShipLengthCm * 12.5f) * TacticalZoomScale;
		BaseSocketOffset = FVector::ZeroVector;
		CameraBoom->SocketOffset = BaseSocketOffset;
		if (Camera) Camera->SetFieldOfView(62.f);
	}
	else
	{
		CameraBoom->bInheritPitch = false;
		CameraBoom->bInheritYaw = true;
		CameraBoom->bEnableCameraLag = true;
		CameraBoom->bInheritRoll = false;
		CameraBoom->bEnableCameraRotationLag = true;
		CameraBoom->CameraRotationLagSpeed = 8.f;
		CameraBoom->SetRelativeRotation(FRotator(-19.f, 0.f, 0.f));
		CameraBoom->TargetArmLength = FMath::Max(6000.f, ShipLengthCm * 3.5f);
		BaseSocketOffset = FVector(0.f, 0.f, FMath::Max(1050.f, ShipLengthCm * 0.62f));
		CameraBoom->SocketOffset = BaseSocketOffset;
		if (Camera) Camera->SetFieldOfView(74.f);
	}
}

void AFighterPawn::ToggleCameraStyle()
{
	CameraStyle = (CameraStyle == ECameraStyle::Tactical25D)
		? ECameraStyle::ActionChase
		: ECameraStyle::Tactical25D;
	ApplyCameraStyle();
}

void AFighterPawn::SetCameraStyle(ECameraStyle Style)
{
	CameraStyle = Style;
	ApplyCameraStyle();
}

void AFighterPawn::TriggerReviewSalvo()
{
	FirePrimary();
	FireSalvo();
}

void AFighterPawn::LockNearestHostile()
{
	if (!LockedTarget.IsValid() || LockedTarget->bDestroyed)
	{
		CycleTargetLock();
	}
}

void AFighterPawn::AddCameraShake(float Amount)
{
	CameraShakeStrength = FMath::Clamp(CameraShakeStrength + Amount, 0.f, 650.f);
}

float AFighterPawn::GetSalvoReadyFraction() const
{
	return 1.f - FMath::Clamp(SalvoTimer / FMath::Max(SalvoCooldown, 0.01f), 0.f, 1.f);
}

void AFighterPawn::SetCutsceneControl(bool bInCutscene)
{
	bCutsceneControl = bInCutscene;
	HullMesh->SetCollisionEnabled(bInCutscene ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryOnly);
	if (bCutsceneControl)
	{
		Velocity = FVector::ZeroVector;
		bBoosting = false;
		VisualBankDeg = 0.f;
		HullMesh->SetRelativeRotation(FRotator::ZeroRotator);
	}
}

void AFighterPawn::ResetFlightState(const FTransform& ResetTransform)
{
	FVector Loc = ResetTransform.GetLocation();
	Loc.Z = 0.f;
	FRotator Rot = ResetTransform.GetRotation().Rotator();
	Rot.Pitch = 0.f;
	Rot.Roll = 0.f;
	SetActorLocationAndRotation(Loc, Rot, false, nullptr, ETeleportType::ResetPhysics);
	HullMesh->SetRelativeRotation(FRotator::ZeroRotator);

	Velocity = FVector::ZeroVector;
	VisualBankDeg = 0.f;
	CurrentThrottle = 0.3f;
	FireTimer = 0.f;
	SalvoTimer = 0.f;
	CurrentShield = MaxShield;
	CurrentHull = MaxHull;
	CurrentBoost = MaxBoost;
	TimeSinceHit = 10.f;
	TimeSinceBoost = 10.f;
	bDestroyed = false;
	bBoosting = false;
	HullMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	HullMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	FlightCombat::ConfigureHullCollision(HullMesh, CurrentFaction);
	CameraShakeStrength = 0.f;
	DamageFlashTimer = HitMarkerTimer = KillMarkerTimer = 0.f;
	DamageSmokeTimer = 0.5f;
	DoubleFireTimer = 0.f;
	PickupBannerTimer = 0.f;
	PickupBannerText.Empty();
	bHasMouseAim = false;
	bKeyboardSteering = false;
	HullMesh->SetVisibility(true, true);
	LockedTarget.Reset();
	ApplyCameraStyle();
}

void AFighterPawn::ApplyShipByKey(FName ShipKey)
{
	const TArray<FShipSpec>& All = FShipCatalog::GetAll();
	const int32 Idx = FShipCatalog::IndexOf(ShipKey);
	if (!All.IsValidIndex(Idx)) return;

	const FShipSpec& Spec = All[Idx];
	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Spec.MeshPath))
	{
		CurrentShipIndex = Idx;
		CurrentShipName = Spec.DisplayName;
		CurrentFaction = Spec.Faction;
		FlightCombat::ConfigureHullCollision(HullMesh, CurrentFaction);
		HullMesh->SetStaticMesh(Mesh);
		RebuildSocketAttachments();
		ApplyCameraStyle();
	}
}

void AFighterPawn::CycleShip(int32 Direction)
{
	const TArray<FShipSpec>& All = FShipCatalog::GetAll();
	if (All.Num() == 0) return;
	const int32 Next = (CurrentShipIndex + Direction + All.Num()) % All.Num();
	ApplyShipByKey(All[Next].Key);
}

void AFighterPawn::RebuildSocketAttachments()
{
	for (FEngineAttachment& Att : EngineAttachments)
	{
		if (Att.Plume) Att.Plume->DestroyComponent();
		if (Att.CorePlume) Att.CorePlume->DestroyComponent();
		if (Att.Light) Att.Light->DestroyComponent();
	}
	EngineAttachments.Empty();
	WeaponSockets.Empty();
	EngineSockets.Empty();

	if (!HullMesh || !HullMesh->GetStaticMesh()) return;

	ShipLengthCm = FMath::Max(900.f, static_cast<float>(HullMesh->GetStaticMesh()->GetBoundingBox().GetSize().X));
	const float BaseScale = FMath::Clamp(ShipLengthCm / 1500.f, 0.55f, 7.5f);
	const FLinearColor ExhaustColor = FShipCatalog::FactionAccent(CurrentFaction);

	UStaticMesh* ConeMesh = PlumeConeMesh
		? PlumeConeMesh.Get()
		: LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
	UMaterialInterface* PlumeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_EnginePlume.M_EnginePlume"));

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
			if (!ConeMesh || !PlumeMat) continue;

			UStaticMeshComponent* Plume = NewObject<UStaticMeshComponent>(this);
			Plume->SetStaticMesh(ConeMesh);
			Plume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Plume->SetCastShadow(false);
			Plume->SetupAttachment(HullMesh, SocketName);
			Plume->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(PlumeMat, Plume);
			MID->SetVectorParameterValue(TEXT("FlameColor"), ExhaustColor);
			Plume->SetMaterial(0, MID);
			Plume->RegisterComponent();

			UStaticMeshComponent* CorePlume = NewObject<UStaticMeshComponent>(this);
			CorePlume->SetStaticMesh(ConeMesh);
			CorePlume->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			CorePlume->SetCastShadow(false);
			CorePlume->SetupAttachment(HullMesh, SocketName);
			CorePlume->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
			UMaterialInstanceDynamic* CoreMID = UMaterialInstanceDynamic::Create(PlumeMat, CorePlume);
			CoreMID->SetVectorParameterValue(TEXT("FlameColor"), FLinearColor::LerpUsingHSV(ExhaustColor, FLinearColor::White, 0.72f));
			CorePlume->SetMaterial(0, CoreMID);
			CorePlume->RegisterComponent();

			UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
			Light->SetLightColor(ExhaustColor);
			Light->SetIntensity(9500.f * BaseScale);
			Light->SetAttenuationRadius(2600.f * BaseScale);
			Light->SetCastShadows(false);
			Light->SetupAttachment(HullMesh, SocketName);
			Light->SetRelativeLocation(FVector(120.f * BaseScale, 0.f, 0.f));
			Light->RegisterComponent();

			FEngineAttachment Att;
			Att.SocketName = SocketName;
			Att.Plume = Plume;
			Att.CorePlume = CorePlume;
			Att.Light = Light;
			Att.BaseScale = BaseScale;
			EngineAttachments.Add(Att);
		}
	}
}

void AFighterPawn::UpdateDriveAudio(float Dt)
{
	if (!GetWorld()->AllowAudioPlayback()) return;
	const bool bActive = !bDestroyed && !bCutsceneControl;
	const bool bBurn = bActive && bBoosting;
	if (bBurn != bWasBoosting)
	{
		if (bBurn)
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("Boost"), 0.25f, 0.4f);
			BurnAudio->FadeIn(0.22f, 0.16f);
		}
		else
		{
			BurnAudio->FadeOut(0.32f, 0.f);
		}
		bWasBoosting = bBurn;
	}
	const float Speed = FMath::Clamp(Velocity.Size2D() / FMath::Max(MaxSpeed, 1.f), 0., 1.);
	const float Power = bActive ? 0.65f * CurrentThrottle + 0.35f * Speed : 0.f;
	const float Volume = bActive ? 0.036f + 0.12f * Power : 0.001f;
	DriveGain = FMath::FInterpTo(DriveGain, Volume, Dt, 8.f);
	EngineAudio->SetVolumeMultiplier(DriveGain);
	EngineAudio->SetPitchMultiplier(0.79f + 0.42f * Power + (bBurn ? 0.12f : 0.f));
}

void AFighterPawn::UpdateExhaustVisuals(float Throttle, bool bBoostActive)
{
	const float Time = GetWorld()->GetTimeSeconds();
	const float Pulse = 0.90f + 0.10f * FMath::Sin(Time * (bBoostActive ? 42.f : 26.f));
	const float BaseFactor = FMath::Lerp(0.45f, 1.45f, FMath::Clamp(Throttle, 0.f, 1.f));
	const float BoostFactor = bBoostActive ? 1.8f : 1.0f;
	const float Factor = BaseFactor * BoostFactor * Pulse;

	const FLinearColor BoostTint = bBoostActive
		? FLinearColor(0.55f, 0.90f, 1.0f)
		: FShipCatalog::FactionAccent(CurrentFaction);

	for (FEngineAttachment& Att : EngineAttachments)
	{
		if (Att.Plume)
		{
			const float Len = 3.8f * Att.BaseScale * Factor;
			const float Width = (bBoostActive ? 1.45f : 1.08f) * Att.BaseScale;
			Att.Plume->SetRelativeLocation(FVector(55.f * Len, 0.f, 0.f));
			Att.Plume->SetRelativeScale3D(FVector(Width, Width, Len));
			if (UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Att.Plume->GetMaterial(0)))
			{
				MID->SetVectorParameterValue(TEXT("FlameColor"), BoostTint);
			}
		}
		if (Att.CorePlume)
		{
			const float CoreLen = 2.6f * Att.BaseScale * Factor;
			const float CoreWidth = (bBoostActive ? 0.72f : 0.52f) * Att.BaseScale;
			Att.CorePlume->SetRelativeLocation(FVector(52.f * CoreLen, 0.f, 0.f));
			Att.CorePlume->SetRelativeScale3D(FVector(CoreWidth, CoreWidth, CoreLen));
		}
		if (Att.Light)
		{
			Att.Light->SetLightColor(BoostTint);
			Att.Light->SetIntensity(9500.f * Att.BaseScale * Factor);
		}
	}
}

void AFighterPawn::NotifyHitConfirmed(bool bKilled)
{
	HitMarkerTimer = 0.16f;
	if (bKilled) KillMarkerTimer = 0.55f;
}

float AFighterPawn::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                               AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || bCutsceneControl || DamageAmount <= 0.f) return 0.f;

	TimeSinceHit = 0.f;
	DamageFlashTimer = 0.22f;
	AddCameraShake(FMath::Clamp(DamageAmount * 6.5f, 90.f, 340.f));
	float Remainder = DamageAmount;

	if (CurrentShield > 0.f)
	{
		const float Absorbed = FMath::Min(CurrentShield, Remainder);
		CurrentShield -= Absorbed;
		if (CurrentShield <= 0.f)
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("ShieldBreak"), 0.4f, 0.75f);
		}
		Remainder -= Absorbed;
		ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(), FLinearColor(0.24f, 0.92f, 1.0f), 1.5f);
	}
	if (Remainder > 0.f)
	{
		CurrentHull = FMath::Max(0.f, CurrentHull - Remainder);
		ASpaceEffectActor::SpawnHitSpark(GetWorld(), GetActorLocation(), FLinearColor(1.0f, 0.46f, 0.20f), 1.6f);
		UBattleAudio::PlayLocal(GetWorld(), TEXT("HullHit"), 0.33f, 0.1f);
	}

	if (CurrentHull <= 0.f)
	{
		bDestroyed = true;
		HullMesh->SetVisibility(false, true);
		HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), 2.8f);
		if (TActorIterator<AMissionOneDirector> It(GetWorld()); It)
		{
			It->NotifyPlayerDestroyed();
		}
	}
	return Applied;
}

void AFighterPawn::EnsureValidTarget()
{
	if (AAIShip* Cur = LockedTarget.Get())
	{
		if (!Cur->bDestroyed && Cur->Faction != CurrentFaction)
		{
			return;
		}
	}
	LockedTarget.Reset();

	float BestDistSq = TNumericLimits<float>::Max();
	const FVector MyLoc = GetActorLocation();
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bArriving || It->bCutsceneShip || It->Faction == CurrentFaction) continue;
		const float D = FVector::DistSquared(MyLoc, It->GetActorLocation());
		if (D < BestDistSq)
		{
			BestDistSq = D;
			LockedTarget = *It;
		}
	}
}

void AFighterPawn::CycleTargetLock()
{
	TArray<AAIShip*> Hostiles;
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (!It->bDestroyed && !It->bArriving && !It->bCutsceneShip && It->Faction != CurrentFaction)
		{
			Hostiles.Add(*It);
		}
	}
	if (Hostiles.Num() == 0)
	{
		LockedTarget.Reset();
		return;
	}
	const FVector MyLoc = GetActorLocation();
	Hostiles.Sort([MyLoc](const AAIShip& A, const AAIShip& B)
	{
		return FVector::DistSquared(MyLoc, A.GetActorLocation()) < FVector::DistSquared(MyLoc, B.GetActorLocation());
	});
	const int32 CurIdx = Hostiles.IndexOfByKey(LockedTarget.Get());
	LockedTarget = Hostiles[(CurIdx + 1) % Hostiles.Num()];
}

FVector AFighterPawn::ComputeLeadPoint(const AAIShip* Target) const
{
	if (!Target)
	{
		return GetActorLocation() + GetActorForwardVector() * 18000.f;
	}
	return FlightCombat::Intercept(GetActorLocation(), Target->GetActorLocation(), Target->GetVelocityVector(), ProjectileSpeed);
}

FVector AFighterPawn::GetAimDirection(FVector* OutConvergencePoint) const
{
	FVector Dir = GetActorForwardVector();
	Dir.Z = 0.f;
	Dir.Normalize();
	FVector Point = GetActorLocation() + Dir * 22000.f;

	if (bHasMouseAim && CameraStyle == ECameraStyle::Tactical25D)
	{
		const FVector ToMouse = WorldAimPoint - GetActorLocation();
		if (ToMouse.Size2D() > 300.f)
		{
			// A fixed cursor should stay on target even during a turn or a boost.
			Dir = ToMouse.GetSafeNormal2D();
			Point = GetActorLocation() + Dir * FMath::Max(ToMouse.Size2D(), ShipLengthCm * 1.1);
		}
		if (OutConvergencePoint) *OutConvergencePoint = Point;
		return Dir;
	}

	if (const AAIShip* Target = LockedTarget.Get())
	{
		if (!Target->bDestroyed)
		{
			const FVector Lead = ComputeLeadPoint(Target);
			const FVector ToLead = FVector(Lead.X - GetActorLocation().X, Lead.Y - GetActorLocation().Y, 0.f).GetSafeNormal();
			if (FVector::DotProduct(Dir, ToLead) > FMath::Cos(FMath::DegreesToRadians(12.f)))
			{
				Dir = ToLead;
				Point = Lead;
			}
		}
	}
	if (OutConvergencePoint) *OutConvergencePoint = Point;
	return Dir;
}

void AFighterPawn::ApplyContactKnockback(const FVector& AwayDir, float Speed)
{
	const FVector Dir = AwayDir.GetSafeNormal2D();
	if (!Dir.IsNearlyZero())
	{
		Velocity = Dir * Speed;
		Velocity.Z = 0.f;
	}
}

void AFighterPawn::ApplyPowerup(EPowerupType Type)
{
	switch (Type)
	{
	case EPowerupType::ShieldBoost:
		// RS2 oPowerup 80: restores 35% of shield & hull.
		CurrentShield = FMath::Min(MaxShield, CurrentShield + MaxShield * 0.35f);
		CurrentHull = FMath::Min(MaxHull, CurrentHull + MaxHull * 0.35f);
		break;
	case EPowerupType::BeamWeapon:
		BeamAmmo = FMath::Min(200, BeamAmmo + 20);
		if (ActiveWeaponMode == EPilotWeaponMode::Pulse) ActiveWeaponMode = EPilotWeaponMode::Beam;
		break;
	case EPowerupType::BoltWeapon:
		BoltAmmo = FMath::Min(200, BoltAmmo + 20);
		if (ActiveWeaponMode == EPilotWeaponMode::Pulse) ActiveWeaponMode = EPilotWeaponMode::Bolt;
		break;
	case EPowerupType::Rockets:
		RocketAmmo = FMath::Min(200, RocketAmmo + 20);
		if (ActiveWeaponMode == EPilotWeaponMode::Pulse) ActiveWeaponMode = EPilotWeaponMode::Rockets;
		break;
	case EPowerupType::DoubleFire:
		DoubleFireTimer = 20.f; // RS2: 500 ticks @ 25 Hz = 20s
		break;
	}
	PickupBannerText = ASpacePowerup::LabelForType(Type);
	PickupBannerColor = ASpacePowerup::ColorForType(Type);
	PickupBannerTimer = 2.6f;
}

void AFighterPawn::SelectWeaponMode(EPilotWeaponMode Mode)
{
	if (Mode == EPilotWeaponMode::Beam && BeamAmmo <= 0) return;
	if (Mode == EPilotWeaponMode::Bolt && BoltAmmo <= 0) return;
	if (Mode == EPilotWeaponMode::Rockets && RocketAmmo <= 0) return;
	if (ActiveWeaponMode != Mode)
	{
		ActiveWeaponMode = Mode;
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WeaponSwitch"), 0.22f);
	}
}

void AFighterPawn::CycleWeaponMode(int32 Direction)
{
	static constexpr EPilotWeaponMode Order[4] = {
		EPilotWeaponMode::Pulse,
		EPilotWeaponMode::Beam,
		EPilotWeaponMode::Bolt,
		EPilotWeaponMode::Rockets,
	};
	int32 Cur = static_cast<int32>(ActiveWeaponMode);
	for (int32 Step = 0; Step < 4; ++Step)
	{
		Cur = (Cur + Direction + 4) % 4;
		const EPilotWeaponMode Cand = Order[Cur];
		if (Cand == EPilotWeaponMode::Pulse ||
		    (Cand == EPilotWeaponMode::Beam && BeamAmmo > 0) ||
		    (Cand == EPilotWeaponMode::Bolt && BoltAmmo > 0) ||
		    (Cand == EPilotWeaponMode::Rockets && RocketAmmo > 0))
		{
			if (ActiveWeaponMode != Cand)
			{
				ActiveWeaponMode = Cand;
				UBattleAudio::PlayLocal(GetWorld(), TEXT("WeaponSwitch"), 0.22f);
			}
			return;
		}
	}
}

void AFighterPawn::FirePrimary()
{
	UWorld* World = GetWorld();
	if (!World || bDestroyed) return;

	// Auto-fallback to infinite Pulse if special ammo ran dry (RS2 oWeapon 176-196).
	if ((ActiveWeaponMode == EPilotWeaponMode::Beam && BeamAmmo <= 0) ||
	    (ActiveWeaponMode == EPilotWeaponMode::Bolt && BoltAmmo <= 0) ||
	    (ActiveWeaponMode == EPilotWeaponMode::Rockets && RocketAmmo <= 0))
	{
		ActiveWeaponMode = EPilotWeaponMode::Pulse;
	}

	FLinearColor BoltColor = CurrentFaction == EShipFaction::Katuri
		? FLinearColor(0.12f, 0.96f, 1.0f)
		: FLinearColor(1.0f, 0.42f, 0.14f);
	float ShotSpeed = ProjectileSpeed;
	float ShotDamage = 26.f;
	float BoltScale = 1.08f;
	EFlightRound RoundVisual = EFlightRound::Plasma;
	FName WeaponCue = TEXT("Cannon");

	if (ActiveWeaponMode == EPilotWeaponMode::Beam)
	{
		BoltColor = FLinearColor(0.42f, 0.58f, 1.0f);
		ShotSpeed = ProjectileSpeed * 1.32f;
		ShotDamage = 42.f;
		BoltScale = 1.28f;
		WeaponCue = TEXT("PlasmaFire");
		BeamAmmo = FMath::Max(0, BeamAmmo - 1);
	}
	else if (ActiveWeaponMode == EPilotWeaponMode::Bolt)
	{
		BoltColor = FLinearColor(1.0f, 0.84f, 0.14f);
		ShotSpeed = ProjectileSpeed * 1.32f;
		ShotDamage = 56.f;
		BoltScale = 1.48f;
		WeaponCue = TEXT("Ion");
		BoltAmmo = FMath::Max(0, BoltAmmo - 1);
	}
	else if (ActiveWeaponMode == EPilotWeaponMode::Rockets)
	{
		BoltColor = FLinearColor(1.0f, 0.30f, 0.06f);
		ShotSpeed = ProjectileSpeed * 1.15f;
		ShotDamage = 72.f;
		BoltScale = 1.32f;
		RoundVisual = EFlightRound::Rocket;
		WeaponCue = TEXT("Rocket");
		RocketAmmo = FMath::Max(0, RocketAmmo - 1);
	}

	FVector ConvPoint;
	const FVector AimDir = GetAimDirection(&ConvPoint);
	const int32 TandemCount = DoubleFireTimer > 0.f ? 2 : 1;

	auto SpawnAt = [this, World, ConvPoint, AimDir, BoltColor, ShotSpeed, ShotDamage, BoltScale, RoundVisual, TandemCount](const FVector& Origin, const FVector& FallbackDir)
	{
		FVector FlatOrigin(Origin.X, Origin.Y, 0.f);
		FVector Dir(ConvPoint.X - FlatOrigin.X, ConvPoint.Y - FlatOrigin.Y, 0.f);
		Dir = Dir.GetSafeNormal();
		if (Dir.IsNearlyZero() || FVector::DotProduct(Dir, FallbackDir) < 0.7f)
		{
			Dir = FVector(FallbackDir.X, FallbackDir.Y, 0.f).GetSafeNormal();
		}
		ASpaceEffectActor::SpawnMuzzleFlash(World, FlatOrigin + Dir * 140.f, Dir, BoltColor, 1.05f * BoltScale);
		for (int32 T = 0; T < TandemCount; ++T)
		{
			FActorSpawnParameters Params;
			Params.Owner = this;
			Params.Instigator = this;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector SpawnLoc = FlatOrigin + Dir * (180.f + T * 420.f);
			if (AFighterProjectile* Bolt = World->SpawnActor<AFighterProjectile>(
				AFighterProjectile::StaticClass(), SpawnLoc, Dir.Rotation(), Params))
			{
				Bolt->InitProjectile(this, Dir * ShotSpeed, BoltColor, CurrentFaction, ShotDamage, BoltScale);
				if (RoundVisual == EFlightRound::Rocket)
				{
					// RS2 pilot rockets fly straight with smoke trail and impact explosion.
					Bolt->ConfigureRound(EFlightRound::Rocket, nullptr);
				}
			}
		}
	};

	if (WeaponSockets.Num() > 0)
	{
		for (const FName SocketName : WeaponSockets)
		{
			const FTransform SockXform = HullMesh->GetSocketTransform(SocketName, RTS_World);
			SpawnAt(SockXform.GetLocation(), AimDir);
		}
	}
	else
	{
		SpawnAt(GetActorLocation() + GetActorForwardVector() * (ShipLengthCm * 0.58f), GetActorForwardVector());
	}

	if ((ActiveWeaponMode == EPilotWeaponMode::Beam && BeamAmmo <= 0) ||
	    (ActiveWeaponMode == EPilotWeaponMode::Bolt && BoltAmmo <= 0) ||
	    (ActiveWeaponMode == EPilotWeaponMode::Rockets && RocketAmmo <= 0))
	{
		ActiveWeaponMode = EPilotWeaponMode::Pulse;
	}

	UBattleAudio::PlayLocal(World, WeaponCue, 0.38f);
}

void AFighterPawn::FireSalvo()
{
	UWorld* World = GetWorld();
	if (!World || bDestroyed) return;

	FVector ConvPoint;
	const FVector AimDir = GetAimDirection(&ConvPoint);
	const FLinearColor SalvoColor(1.0f, 0.26f, 0.90f);

	auto SpawnHeavy = [this, World, ConvPoint, AimDir, SalvoColor](const FVector& Origin, const FVector& FallbackDir)
	{
		FVector FlatOrigin(Origin.X, Origin.Y, 0.f);
		FVector Dir(ConvPoint.X - FlatOrigin.X, ConvPoint.Y - FlatOrigin.Y, 0.f);
		Dir = Dir.GetSafeNormal();
		if (Dir.IsNearlyZero() || FVector::DotProduct(Dir, FallbackDir) < 0.7f)
		{
			Dir = FVector(FallbackDir.X, FallbackDir.Y, 0.f).GetSafeNormal();
		}
		ASpaceEffectActor::SpawnMuzzleFlash(World, FlatOrigin + Dir * 180.f, Dir, SalvoColor, 1.85f);
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.Instigator = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AFighterProjectile* Bolt = World->SpawnActor<AFighterProjectile>(
			AFighterProjectile::StaticClass(), FlatOrigin + Dir * 220.f, Dir.Rotation(), Params))
		{
			Bolt->InitProjectile(this, Dir * (ProjectileSpeed * 1.15f),
			                     SalvoColor, CurrentFaction, 72.f, 1.95f);
		}
	};

	if (WeaponSockets.Num() > 0)
	{
		for (const FName SocketName : WeaponSockets)
		{
			const FTransform SockXform = HullMesh->GetSocketTransform(SocketName, RTS_World);
			SpawnHeavy(SockXform.GetLocation(), AimDir);
		}
	}
	else
	{
		SpawnHeavy(GetActorLocation() + GetActorForwardVector() * (ShipLengthCm * 0.62f), GetActorForwardVector());
	}
	AddCameraShake(160.f);
	UBattleAudio::PlayLocal(GetWorld(), TEXT("SalvoFire"), 0.46f);
}

void AFighterPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Dt = FMath::Min(DeltaTime, 0.05f);

	FireTimer = FMath::Max(0.f, FireTimer - Dt);
	SalvoTimer = FMath::Max(0.f, SalvoTimer - Dt);
	HitMarkerTimer = FMath::Max(0.f, HitMarkerTimer - Dt);
	KillMarkerTimer = FMath::Max(0.f, KillMarkerTimer - Dt);
	DamageFlashTimer = FMath::Max(0.f, DamageFlashTimer - Dt);
	DoubleFireTimer = FMath::Max(0.f, DoubleFireTimer - Dt);
	PickupBannerTimer = FMath::Max(0.f, PickupBannerTimer - Dt);
	TimeSinceHit += Dt;
	TimeSinceBoost += Dt;

	if (bCutsceneControl || bDestroyed)
	{
		UpdateDriveAudio(Dt);
		UpdateExhaustVisuals(0.4f, false);
		return;
	}

	// Damaged-hull smoke/fire sparks when below 65% hull (RS2 P1).
	if (MaxHull > 0.f && CurrentHull < MaxHull * 0.65f)
	{
		DamageSmokeTimer -= Dt;
		if (DamageSmokeTimer <= 0.f)
		{
			const float Ratio = FMath::Clamp(CurrentHull / MaxHull, 0.f, 1.f);
			DamageSmokeTimer = FMath::Lerp(0.18f, 0.72f, Ratio);
			const FVector SparkLoc = GetActorLocation() + FVector(FMath::FRandRange(-420.f, 420.f), FMath::FRandRange(-420.f, 420.f), 0.f);
			ASpaceEffectActor::SpawnHitSpark(GetWorld(), SparkLoc, FLinearColor(1.0f, 0.45f, 0.14f), 0.95f);
		}
	}

	if (TimeSinceHit >= 3.6f && CurrentShield < MaxShield)
	{
		if (TimeSinceHit - Dt < 3.6f && CurrentShield < MaxShield * 0.75f)
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("Recharge"), 0.14f);
		}
		CurrentShield = FMath::Min(MaxShield, CurrentShield + 34.f * Dt);
	}

	EnsureValidTarget();

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;

	if (PC->WasInputKeyJustPressed(EKeys::R))
	{
		if (ASpaceFighterGameMode* GM = GetWorld()->GetAuthGameMode<ASpaceFighterGameMode>())
		{
			GM->ResetArena();
		}
		return;
	}
	if (PC->WasInputKeyJustPressed(EKeys::C)) ToggleCameraStyle();
	if (PC->WasInputKeyJustPressed(EKeys::F1)) SelectWeaponMode(EPilotWeaponMode::Pulse);
	if (PC->WasInputKeyJustPressed(EKeys::F2)) SelectWeaponMode(EPilotWeaponMode::Beam);
	if (PC->WasInputKeyJustPressed(EKeys::F3)) SelectWeaponMode(EPilotWeaponMode::Bolt);
	if (PC->WasInputKeyJustPressed(EKeys::F4)) SelectWeaponMode(EPilotWeaponMode::Rockets);
	if (PC->WasInputKeyJustPressed(EKeys::Tab) || PC->WasInputKeyJustPressed(EKeys::X)) CycleWeaponMode(1);
	if (PC->WasInputKeyJustPressed(EKeys::Z)) CycleWeaponMode(-1);
	if (PC->WasInputKeyJustPressed(EKeys::T) || PC->WasInputKeyJustPressed(EKeys::MiddleMouseButton))
	{
		CycleTargetLock();
		if (LockedTarget.IsValid()) UBattleAudio::PlayLocal(GetWorld(), TEXT("TargetLock"), 0.19f);
	}
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollUp) && CameraStyle == ECameraStyle::Tactical25D)
	{
		TacticalZoomScale = FMath::Clamp(TacticalZoomScale - 0.10f, 0.65f, 2.20f);
		ApplyCameraStyle();
	}
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollDown) && CameraStyle == ECameraStyle::Tactical25D)
	{
		TacticalZoomScale = FMath::Clamp(TacticalZoomScale + 0.10f, 0.65f, 2.20f);
		ApplyCameraStyle();
	}
	if (!GetWorld()->GetAuthGameMode<AMissionOneGameMode>())
	{
		if (PC->WasInputKeyJustPressed(EKeys::LeftBracket)) CycleShip(-1);
		if (PC->WasInputKeyJustPressed(EKeys::RightBracket)) CycleShip(1);
	}

	// 2.5D turning: crisp keyboard yaw OR smooth mouse-on-plane cursor aiming.
	float KeyYaw = 0.f;
	if (PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right)) KeyYaw += 1.f;
	if (PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left)) KeyYaw -= 1.f;

	float MouseX = 0.f, MouseY = 0.f;
	bHasMouseAim = false;
	if (CameraStyle == ECameraStyle::Tactical25D && PC->GetMousePosition(MouseX, MouseY))
	{
		const FVector2D Cursor(MouseX, MouseY);
		if (!FMath::IsNearlyZero(KeyYaw)) bKeyboardSteering = true;
		else if (FVector2D::DistSquared(Cursor, AimCursorScreen) > 1.f ||
		         PC->IsInputKeyDown(EKeys::LeftMouseButton) || PC->IsInputKeyDown(EKeys::RightMouseButton))
		{
			bKeyboardSteering = false;
		}
		AimCursorScreen = Cursor;
		FVector RayOrigin, RayDir;
		if (PC->DeprojectScreenPositionToWorld(MouseX, MouseY, RayOrigin, RayDir) && FMath::Abs(RayDir.Z) > 0.001f)
		{
			const float T = -RayOrigin.Z / RayDir.Z;
			if (T > 0.f)
			{
				WorldAimPoint = RayOrigin + RayDir * T;
				WorldAimPoint.Z = 0.f;
				bHasMouseAim = !bKeyboardSteering;
			}
		}
	}

	float TurnVisualSign = KeyYaw;
	if (!FMath::IsNearlyZero(KeyYaw))
	{
		AddActorWorldRotation(FRotator(0.f, KeyYaw * YawRateDeg * Dt, 0.f));
	}
	else if (bHasMouseAim && CameraStyle == ECameraStyle::Tactical25D)
	{
		const FVector ToAim(WorldAimPoint.X - GetActorLocation().X, WorldAimPoint.Y - GetActorLocation().Y, 0.f);
		if (ToAim.Size2D() > 300.f)
		{
			const FRotator Cur = GetActorRotation();
			const FRotator Desired(0.f, ToAim.Rotation().Yaw, 0.f);
			const float Diff = FMath::FindDeltaAngleDegrees(Cur.Yaw, Desired.Yaw);
			TurnVisualSign = FMath::Clamp(Diff / 45.f, -1.f, 1.f);
			const FRotator Next = FMath::RInterpConstantTo(Cur, Desired, Dt, YawRateDeg * 1.45f);
			SetActorRotation(FRotator(0.f, Next.Yaw, 0.f));
		}
	}

	// Cosmetic 3D banking on HullMesh so turns feel lush while combat stays strictly 2.5D!
	const float TargetBank = FMath::Clamp(TurnVisualSign * 28.f, -30.f, 30.f);
	VisualBankDeg = FMath::FInterpTo(VisualBankDeg, TargetBank, Dt, 8.f);
	HullMesh->SetRelativeRotation(FRotator(0.f, 0.f, VisualBankDeg));

	// Thrust, strafe & boost on Z = 0.
	const bool bThrust = PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up);
	const bool bBrake = PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down);
	float Strafe = 0.f;
	if (PC->IsInputKeyDown(EKeys::E)) Strafe += 1.f;
	if (PC->IsInputKeyDown(EKeys::Q)) Strafe -= 1.f;

	const bool bWantsBoost = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
	bBoosting = bWantsBoost && CurrentBoost > 2.f;
	if (bBoosting)
	{
		CurrentBoost = FMath::Max(0.f, CurrentBoost - 30.f * Dt);
		TimeSinceBoost = 0.f;
	}
	else if (TimeSinceBoost >= 0.85f && CurrentBoost < MaxBoost)
	{
		CurrentBoost = FMath::Min(MaxBoost, CurrentBoost + 26.f * Dt);
	}

	const float BoostFactor = bBoosting ? BoostMultiplier : 1.0f;
	if (bThrust || bBoosting)
	{
		Velocity += GetActorForwardVector() * (ThrustAcceleration * BoostFactor * Dt);
	}
	if (!FMath::IsNearlyZero(Strafe))
	{
		Velocity += GetActorRightVector() * (Strafe * StrafeAcceleration * Dt);
	}

	const float Drag = bBrake ? BrakeDrag : PassiveDrag;
	Velocity *= FMath::Exp(-Drag * Dt);
	Velocity.Z = 0.f;

	const float SpeedCap = MaxSpeed * BoostFactor;
	if (Velocity.SizeSquared() > FMath::Square(SpeedCap))
	{
		Velocity = Velocity.GetSafeNormal() * SpeedCap;
	}

	FHitResult MoveHit;
	AddActorWorldOffset(Velocity * Dt, true, &MoveHit);
	if (MoveHit.bBlockingHit)
	{
		Velocity = FVector::VectorPlaneProject(Velocity, MoveHit.Normal) * 0.45f;
		Velocity.Z = 0.f;
	}

	FVector Loc = GetActorLocation();
	if (!FMath::IsNearlyZero(Loc.Z, 0.1f))
	{
		Loc.Z = 0.f;
		SetActorLocation(Loc);
	}

	// Subtle dynamic FOV kick during boost + decaying camera shake offset.
	if (Camera)
	{
		const float BaseFOV = CameraStyle == ECameraStyle::Tactical25D ? 62.f : 74.f;
		Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, bBoosting ? BaseFOV + 7.f : BaseFOV, Dt, 6.f));
	}
	if (CameraBoom)
	{
		if (CameraShakeStrength > 1.f)
		{
			const FVector Jitter(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-0.5f, 0.5f));
			CameraBoom->SocketOffset = BaseSocketOffset + Jitter * CameraShakeStrength * (CameraStyle == ECameraStyle::Tactical25D ? 0.2f : 1.f);
			CameraShakeStrength = FMath::FInterpTo(CameraShakeStrength, 0.f, Dt, 10.f);
		}
		else
		{
			CameraShakeStrength = 0.f;
			CameraBoom->SocketOffset = BaseSocketOffset;
		}
	}

	const float TargetThrottle = bBoosting ? 1.0f : (bThrust ? 0.85f : (bBrake ? 0.08f : 0.35f));
	CurrentThrottle = FMath::FInterpTo(CurrentThrottle, TargetThrottle, Dt, 8.f);
	UpdateDriveAudio(Dt);
	UpdateExhaustVisuals(CurrentThrottle, bBoosting);

	if ((PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::LeftMouseButton)) && FireTimer <= 0.f)
	{
		FirePrimary();
		FireTimer = FireCooldown;
	}
	if ((PC->IsInputKeyDown(EKeys::RightMouseButton) || PC->IsInputKeyDown(EKeys::F)) && SalvoTimer <= 0.f)
	{
		FireSalvo();
		SalvoTimer = SalvoCooldown;
	}
}
