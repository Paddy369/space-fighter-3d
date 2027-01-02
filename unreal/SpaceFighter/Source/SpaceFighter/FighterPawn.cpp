#include "FighterPawn.h"
#include "PilotHulls.h"
#include "PilotRefits.h"
#include "Gamepad.h"
#include "Comms.h"
#include "FleetCommand.h"
#include "FlightCombat.h"

#include "AIShip.h"
#include "BattleAudio.h"
#include "BattleVFX.h"
#include "CombatRegistry.h"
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
#include "GameConfig.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameMenu.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "MissionOneDirector.h"
#include "MissionOneGameMode.h"
#include "Sound/SoundBase.h"
#include "SpaceEffectActor.h"
#include "SpaceFighterGameMode.h"
#include "TargetShip.h"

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
}

void AFighterPawn::BeginPlay()
{
	Super::BeginPlay();
	FSpaceGameConfig::Reload();
	ApplyConfig();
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
	if (USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld()))
	{
		if (!FParse::Param(FCommandLine::Get(), TEXT("SelfReview")))
		{
			CameraStyle = Menu->GetPreferredCameraStyle();
			TacticalZoomScale = Menu->GetTacticalZoomScale();
		}
	}
	ApplyCameraStyle();
}

// Shallow enough that the horizon sits just above the middle of the screen.
static constexpr float ChasePitch = -10.f;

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
		CameraBoom->CameraLagSpeed = 24.f;
		CameraBoom->bInheritRoll = false;
		CameraBoom->bEnableCameraRotationLag = true;
		CameraBoom->CameraRotationLagSpeed = 8.f;
		CameraBoom->SetRelativeRotation(FRotator(ChasePitch, 0.f, 0.f));
		CameraBoom->TargetArmLength = FMath::Max(6000.f, ShipLengthCm * 3.5f);
		BaseSocketOffset = FVector(0.f, 0.f, FMath::Max(700.f, ShipLengthCm * 0.42f));
		CameraBoom->SocketOffset = BaseSocketOffset;
		if (Camera) Camera->SetFieldOfView(74.f);
	}
}

void AFighterPawn::OrderWings(int32 Key)
{
	static const EWingOrder Orders[] = {EWingOrder::Attack, EWingOrder::Cover, EWingOrder::FormUp, EWingOrder::Free};
	auto* Command = GetWorld()->GetSubsystem<UFleetCommandSubsystem>();
	if (!Command || !Command->GiveOrder(Orders[Key]))
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("BoostEmpty"), .22f, .3f);
		return;
	}
	UBattleAudio::PlayLocal(GetWorld(), TEXT("TargetLock"), .22f, .1f, 1.2f);
	switch (Orders[Key])
	{
	case EWingOrder::Attack: UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Attack"), TEXT("Any_AttackB")}, 0.f); break;
	case EWingOrder::Cover: UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Cover"), TEXT("Any_CoverB")}, 0.f); break;
	case EWingOrder::FormUp: UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_FormUp")}, 0.f); break;
	default: UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_Free")}, 0.f);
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

void AFighterPawn::SetTacticalZoomScale(float NewScale)
{
	TacticalZoomScale = FMath::Clamp(NewScale, 0.65f, 2.20f);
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
	const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
	const float Scale = Menu ? Menu->GetCameraShakeScale() : 1.f;
	CameraShakeStrength = FMath::Clamp(CameraShakeStrength + Amount * Scale, 0.f, 650.f);
	Gamepad::Rumble(Cast<APlayerController>(GetController()), Amount * Scale / 320.f, .12f + Amount / 1500.f);
}

void AFighterPawn::AddCameraKick(const FVector& Direction, float Amount)
{
	const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
	// The spring peaks at about a thirtieth of its starting speed.
	CameraKickSpeed += Direction.GetSafeNormal() * Amount * 30.f * (Menu ? Menu->GetCameraShakeScale() : 1.f);
	CameraKickSpeed = CameraKickSpeed.GetClampedToMaxSize(42000.);
}

float AFighterPawn::GetSalvoReadyFraction() const
{
	return 1.f - FMath::Clamp(SalvoTimer / FMath::Max(SalvoCooldown, 0.01f), 0.f, 1.f);
}

void AFighterPawn::SetCutsceneControl(bool bInCutscene)
{
	bCutsceneControl = bInCutscene;
	HullMesh->SetCollisionEnabled(bInCutscene ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	if (bCutsceneControl)
	{
		Velocity = FVector::ZeroVector;
        VerticalVelocity = LastStrafe = StrafeTapTimer = BoostKick = SalvoPrep = CameraRollDeg = HullFlash = 0.f;
        LastLift = 0;
        bBoostEmpty = false;
		bBoosting = false;
		CurrentStrafe = 0.f;
		VisualBankDeg = 0.f;
        VisualPitchDeg = 0.f;
        CameraBoom->TargetOffset = FVector::ZeroVector;
		CancelFlip();
		HullMesh->SetRelativeRotation(FRotator::ZeroRotator);
	}
}

bool AFighterPawn::ReadPadAim(const APlayerController& PC, float Dt)
{
	const FVector2D Stick = Gamepad::Stick(PC, true);
	if (CameraStyle == ECameraStyle::ActionChase)
	{
		// Turn more slowly while the crosshair rests on a target.
		const double Ease = bPadOnTarget ? .6 : 1.;
		const FVector2D Goal(.5 + Stick.X*.35*Ease, .5 - Stick.Y*.42*Ease);
		PadCursor = FMath::Vector2DInterpTo(PadCursor, Goal, Dt, 11.f);
		PadHeading = GetActorForwardVector();
		return true;
	}
	PadCursor = FVector2D(.5, .5);
	const FVector Here = GetActorLocation();
	if (!Stick.IsNearlyZero() && Camera)
		PadHeading = (Camera->GetRightVector()*Stick.X + Camera->GetUpVector()*Stick.Y).GetSafeNormal2D();
	if (PadHeading.IsNearlyZero()) PadHeading = GetActorForwardVector().GetSafeNormal2D();
	WorldAimPoint = Here + PadHeading*FMath::Max(9000.f, ShipLengthCm*3.f);
	// Pull the aim onto the lead point nearest to the stick's direction.
	double Best = FMath::Cos(FMath::DegreesToRadians(9.));
	const EShipFaction HostileSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
		for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetFactionShips(HostileSide))
		{
			const AAIShip* Ship = Ptr.Get();
			if (!Ship || Ship->bDestroyed || Ship->bArriving || Ship->bEscaped || FVector::Dist2D(Here, Ship->GetActorLocation()) > 34000.) continue;
			const FVector Lead = ComputeLeadPoint(Ship);
			const double Match = FVector::DotProduct((Lead - Here).GetSafeNormal2D(), PadHeading);
			if (Match <= Best) continue;
			Best = Match;
			WorldAimPoint = Lead;
		}
	FVector2D Screen;
	if (PC.ProjectWorldLocationToScreen(WorldAimPoint, Screen)) AimCursorScreen = Screen;
	return true;
}

void AFighterPawn::DrainShield(float Amount)
{
	const bool bHad = CurrentShield > 0.f;
	CurrentShield = FMath::Max(0.f, CurrentShield - Amount);
	TimeSinceHit = FMath::Min(TimeSinceHit, 1.f);
	if (bHad && CurrentShield <= 0.f) UBattleAudio::PlayLocal(GetWorld(), TEXT("ShieldBreak"), .3f);
}

bool AFighterPawn::UsesHeat() const
{
	return ActiveWeaponMode == EPilotWeaponMode::Pulse && !HasTwinLaser();
}

float AFighterPawn::NextShotDelay() const
{
	if (HasTwinLaser() && ActiveWeaponMode == EPilotWeaponMode::Pulse) return FlightCombat::GetTwinLaserCycle();
	return bOverheated && UsesHeat() ? FireCooldown / FSpaceGameConfig::Get().PlayerOverheatRate : FireCooldown;
}

void AFighterPawn::UpdateHeat(float Dt)
{
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	const float Was = ShotIdle;
	ShotIdle += Dt;
	VentFlash = FMath::Max(0.f, VentFlash - Dt);
	// The trigger counts as released once a shot is overdue.
	const float Released = NextShotDelay() + .07f;
	if (ShotIdle < Released) return;
	if (Was < Released && !bOverheated && Heat >= Cfg.PlayerHeatVent)
	{
		Heat = 0.f;
		ChargedShots = FMath::RoundToInt(Cfg.PlayerVentShots);
		VentFlash = .6f;
		UBattleAudio::PlayLocal(GetWorld(), TEXT("WeaponSwitch"), .34f, 0.f, 1.3f);
		if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
			for (const float Side : {-1.f, 1.f})
				FX->EmitRcsJet(GetActorLocation() + GetActorRightVector()*Side*HullHalfExtents.Y*.6f, GetActorRightVector()*Side, 1.f);
		return;
	}
	Heat = FMath::Max(0.f, Heat - Cfg.PlayerHeatCooling * Dt);
	if (Heat <= 0.f) bOverheated = false;
}

float AFighterPawn::GunScale() const
{
	const float Refit = RefitScale(TEXT("damage"));
	// The [Player] damage is per gun on the two-gun Vesper.
	return PilotHull == INDEX_NONE ? Refit : Refit * PilotHulls::All[PilotHull].Damage * 2.f / FMath::Max(1, WeaponSockets.Num());
}

float AFighterPawn::RefitScale(const TCHAR* Key) const
{
	return PilotRefits::Scale(Refits, Key);
}

void AFighterPawn::ApplyConfig()
{
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	MaxSpeed = Cfg.PlayerMaxSpeed * RefitScale(TEXT("drive"));
	ThrustAcceleration = Cfg.PlayerThrustAcceleration * RefitScale(TEXT("drive"));
	StrafeAcceleration = Cfg.PlayerStrafeAcceleration * RefitScale(TEXT("drive"));
	BoostMultiplier = Cfg.PlayerBoostMultiplier;
	PassiveDrag = Cfg.PlayerPassiveDrag;
	BrakeDrag = Cfg.PlayerBrakeDrag;
	YawRateDeg = Cfg.PlayerYawRateDeg;
	MaxShield = Cfg.PlayerMaxShield * RefitScale(TEXT("shield"));
	MaxHull = Cfg.PlayerMaxHull * RefitScale(TEXT("hull"));
	FireCooldown = Cfg.PlayerFireCooldown / RefitScale(TEXT("rate"));
	SalvoCooldown = Cfg.PlayerSalvoCooldown / RefitScale(TEXT("salvo"));
	ProjectileSpeed = Cfg.PlayerProjectileSpeed;
	if (PilotHull != INDEX_NONE)
	{
		const PilotHulls::FHull& Hull = PilotHulls::All[PilotHull];
		MaxSpeed *= Hull.Speed;
		ThrustAcceleration *= Hull.Speed;
		StrafeAcceleration *= Hull.Speed;
		YawRateDeg *= Hull.Turn;
		MaxHull *= Hull.Hull;
		MaxShield *= Hull.Shield;
		FireCooldown /= Hull.Rate;
		SalvoCooldown /= Hull.SalvoRate;
	}
}

void AFighterPawn::ResetFlightState(const FTransform& ResetTransform)
{
	ApplyConfig();
	FVector Loc = ResetTransform.GetLocation();
	Loc.Z = 0.f;
	FRotator Rot = ResetTransform.GetRotation().Rotator();
	Rot.Pitch = 0.f;
	Rot.Roll = 0.f;
	SetActorLocationAndRotation(Loc, Rot, false, nullptr, ETeleportType::ResetPhysics);
	CancelFlip();
	FlipCooldownTimer = 0.f;
	HullMesh->SetRelativeRotation(FRotator::ZeroRotator);

	Velocity = FVector::ZeroVector;
    VerticalVelocity = LastStrafe = StrafeTapTimer = BoostKick = SalvoPrep = CameraRollDeg = HullFlash = 0.f;
    LastLift = 0;
    bBoostEmpty = bBoostLatched = false;
	VisualBankDeg = 0.f;
	VisualPitchDeg = 0.f;
	CameraBoom->TargetOffset = FVector::ZeroVector;
	CurrentThrottle = 0.3f;
	CurrentStrafe = 0.f;
	FireTimer = 0.f;
	Heat = VentFlash = 0.f;
	ChargedShots = 0;
	bOverheated = false;
	ShotIdle = 10.f;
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
	FlyLift = 0.f;
	HullMesh->SetVisibility(true, true);
	if (HullMesh->GetStaticMesh() && FShipCatalog::GetAll().IsValidIndex(CurrentShipIndex))
	{
		HullMesh->SetRelativeScale3D(FVector(FShipCatalog::GetAll()[CurrentShipIndex].ModelScale * FSpaceGameConfig::Get().GlobalShipScale));
	}
	LockedTarget.Reset();
	RecentLocks.Reset();
	LockCycleTimer = 0.f;
	ApplyCameraStyle();
}

void AFighterPawn::ResetWeaponLoadout()
{
	ActiveWeaponMode = EPilotWeaponMode::Pulse;
	BeamAmmo = 0;
	BoltAmmo = 0;
	RocketAmmo = 0;
	DoubleFireTimer = 0.f;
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
		HullMesh->SetRelativeScale3D(FVector(Spec.ModelScale * FSpaceGameConfig::Get().GlobalShipScale));
		FShipCatalog::ApplyFinishes(HullMesh);
		RebuildSocketAttachments();
		ApplyCameraStyle();

		// Keep FlightRange target dummy aligned to the opposing faction channel for all 28 hulls.
		const EShipFaction TargetSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
		for (TActorIterator<ATargetShip> It(GetWorld()); It; ++It)
		{
			It->SetTargetFaction(TargetSide);
		}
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
		if (Att.Light) Att.Light->DestroyComponent();
	}
	EngineAttachments.Empty();
	WeaponSockets.Empty();
	EngineSockets.Empty();

	if (!HullMesh || !HullMesh->GetStaticMesh()) return;

	const float MeshScale = FMath::Max(0.1f, static_cast<float>(HullMesh->GetRelativeScale3D().X));
	const FVector MeshExtent = HullMesh->GetStaticMesh()->GetBoundingBox().GetExtent();
	HullHalfExtents = FVector(
		FMath::Max(250.f, static_cast<float>(MeshExtent.X) * MeshScale),
		FMath::Max(200.f, static_cast<float>(MeshExtent.Y) * MeshScale),
		FMath::Max(90.f,  static_cast<float>(MeshExtent.Z) * MeshScale));
	ShipLengthCm = FMath::Max(900.f, static_cast<float>(MeshExtent.X) * 2.f * MeshScale);
	const float BaseScale = FMath::Clamp(ShipLengthCm / 1500.f, 0.55f, 7.5f);
	const FLinearColor ExhaustColor = FShipCatalog::FactionAccent(CurrentFaction);

	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		FX->AttachEngines(HullMesh, ExhaustColor, BaseScale / MeshScale);
	}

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
			UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
			Light->SetLightColor(ExhaustColor);
			Light->SetIntensity(9500.f * BaseScale);
			Light->SetAttenuationRadius(2600.f * BaseScale);
			Light->SetCastShadows(false);
			Light->SetupAttachment(HullMesh, SocketName);
			Light->SetRelativeLocation(FVector(120.f * BaseScale / MeshScale, 0.f, 0.f));
			Light->RegisterComponent();

			FEngineAttachment Att;
			Att.Light = Light;
			Att.BaseScale = BaseScale;
			Att.LocalY = static_cast<float>(HullMesh->GetSocketTransform(SocketName, RTS_Component).GetLocation().Y);
			EngineAttachments.Add(Att);
		}
	}
}

void AFighterPawn::UpdateDriveAudio(float Dt)
{
	if (!GetWorld()->AllowAudioPlayback()) return;
	const float Master = USpaceMenuSubsystem::GetEffectsVolumeForWorld(GetWorld());
	const bool bActive = !bDestroyed && !bCutsceneControl;
	const bool bBurn = bActive && bBoosting;
	if (bBurn != bWasBoosting)
	{
		if (bBurn)
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("Boost"), 0.25f, 0.4f);
			BurnAudio->FadeIn(0.22f, 0.16f * Master);
		}
		else
		{
			BurnAudio->FadeOut(0.32f, 0.f);
		}
		bWasBoosting = bBurn;
	}
	if (bBurn)
	{
		BurnAudio->SetVolumeMultiplier(0.16f * Master);
	}
	const float Speed = FMath::Clamp(Velocity.Size2D() / FMath::Max(MaxSpeed, 1.f), 0., 1.);
	const float Power = bActive ? 0.65f * CurrentThrottle + 0.35f * Speed : 0.f;
	const float Volume = bActive ? (0.036f + 0.12f * Power) * Master : 0.001f * Master;
	DriveGain = FMath::FInterpTo(DriveGain, Volume, Dt, 8.f);
	EngineAudio->SetVolumeMultiplier(DriveGain);
	EngineAudio->SetPitchMultiplier(.78f + .38f*Power + (bBurn ? .14f : 0.f) + .06f*FMath::Abs(CurrentStrafe)
        + .05f*FMath::Clamp(VerticalVelocity/6600.f,-1.f,1.f));
    EngineAudio->SetLowPassFilterEnabled(true);
    EngineAudio->SetLowPassFilterFrequency(FMath::Lerp(1800.f,9500.f,FMath::Clamp(Power+(bBurn ? .35f : 0.f),0.f,1.f)));
}

void AFighterPawn::UpdateExhaustVisuals(float Throttle, bool bBoostActive, float Strafe)
{
	const float Time = GetWorld()->GetTimeSeconds();
	const float Pulse = 0.90f + 0.10f * FMath::Sin(Time * (bBoostActive ? 42.f : 26.f));
	const float BaseFactor = FMath::Lerp(0.45f, 1.45f, FMath::Clamp(Throttle, 0.f, 1.f));
	const float BoostFactor = bBoostActive ? 1.8f : 1.0f;
	const float Factor = BaseFactor * BoostFactor * Pulse;
	const float StrafeMag = FMath::Abs(Strafe);
	const float PushDirSign = StrafeMag > 0.05f ? -FMath::Sign(Strafe) : 0.f;

	const FLinearColor BoostTint = bBoostActive
		? FLinearColor(0.55f, 0.90f, 1.0f)
		: FShipCatalog::FactionAccent(CurrentFaction);

	if (UBattleVFX* FX = GetWorld()->GetSubsystem<UBattleVFX>())
	{
		FX->Throttle(HullMesh, Throttle, bBoostActive, Strafe);
	}
	for (FEngineAttachment& Att : EngineAttachments)
	{
		if (Att.Light)
		{
			const float SideFactor = (PushDirSign != 0.f && Att.LocalY * PushDirSign > 10.f) ? (1.f + 0.45f * StrafeMag) : 1.f;
			Att.Light->SetLightColor(BoostTint);
			Att.Light->SetIntensity(9500.f * Att.BaseScale * Factor * SideFactor);
		}
	}
}

void AFighterPawn::NotifyHitConfirmed(bool bKilled, bool bShield, bool bBreak)
{
    bShieldMarker = bShield;
    if (bBreak) BreakMarker = .34f;
    if (bKilled) UBattleAudio::PlayLocal(GetWorld(), TEXT("KillConfirm"), .26f, .12f);
    else UBattleAudio::PlayLocal(GetWorld(), bShield ? TEXT("HitTickShield") : TEXT("HitTickHull"), .15f, .065f);
	HitMarkerTimer = 0.16f;
	if (bKilled) KillMarkerTimer = 0.55f;
}

float AFighterPawn::TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
                               AController* EventInstigator, AActor* DamageCauser)
{
	DamageAmount *= FSpaceGameConfig::Get().PilotDamageMultiplier;
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bDestroyed || bCutsceneControl || DamageAmount <= 0.f) return 0.f;

	TimeSinceHit = 0.f;
	DamageFlashTimer = 0.22f;
	if (DamageCauser)
	{
		const FVector ToAttacker = DamageCauser->GetActorLocation() - GetActorLocation();
		if (!ToAttacker.IsNearlyZero()) LastDamageDirection = ToAttacker.GetSafeNormal2D();
	}
#if WITH_EDITOR
	static const bool bLogHits = FParse::Param(FCommandLine::Get(), TEXT("FlightHits"));
	if (bLogHits) UE_LOG(LogTemp, Display, TEXT("Hit %.0f by %s of %s, shield %.0f hull %.0f"), DamageAmount, *GetNameSafe(DamageCauser),
		DamageCauser && Cast<AAIShip>(DamageCauser->GetOwner()) ? *Cast<AAIShip>(DamageCauser->GetOwner())->ShipKey.ToString() : TEXT("-"), CurrentShield, CurrentHull);
#endif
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
		else
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("ShieldHit"), 0.28f, 0.10f);
		}
		Remainder -= Absorbed;
		ASpaceEffectActor::SpawnShieldRipple(GetWorld(), GetActorLocation(), FLinearColor(0.24f, 0.92f, 1.0f), 1.5f, this, DamageCauser);
	}
	if (Remainder > 0.f)
	{
		HullFlash = 1.f;
        CurrentHull = FMath::Max(0.f, CurrentHull - Remainder);
		ASpaceEffectActor::SpawnHitSpark(GetWorld(), GetActorLocation(), FLinearColor(1.0f, 0.46f, 0.20f), 1.6f);
		UBattleAudio::PlayLocal(GetWorld(), TEXT("HullHit"), 0.33f, 0.1f);
		if (CurrentHull > 0.f && CurrentHull < MaxHull * .3f)
			UCommsSubsystem::Chatter(GetWorld(), {TEXT("Any_LowHull"), TEXT("Any_LowHullB")}, 45.f);
	}

	if (CurrentHull <= 0.f)
	{
		bDestroyed = true;
		HullMesh->SetVisibility(false, true);
		HullMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ASpaceEffectActor::SpawnExplosion(GetWorld(), GetActorLocation(), 2.8f);
		ASpaceEffectActor::SpawnWreckage(GetWorld(), GetActorLocation(), Velocity, CurrentFaction, ShipLengthCm);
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
		if (!Cur->bDestroyed && !Cur->bEscaped && Cur->Faction != CurrentFaction)
		{
			return;
		}
	}
	LockedTarget.Reset();

	float BestScore = TNumericLimits<float>::Max();
	const EShipFaction HostileSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetFactionShips(HostileSide))
		{
			AAIShip* Ship = Ptr.Get();
			if (!Ship || Ship->bDestroyed || Ship->bEscaped || Ship->bArriving || Ship->bCutsceneShip) continue;
			const float D = TargetScore(*Ship);
			if (D < BestScore)
			{
				BestScore = D;
				LockedTarget = Ship;
			}
		}
		return;
	}
	for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
	{
		if (It->bDestroyed || It->bEscaped || It->bArriving || It->bCutsceneShip || It->Faction == CurrentFaction) continue;
		const float D = TargetScore(**It);
		if (D < BestScore)
		{
			BestScore = D;
			LockedTarget = *It;
		}
	}
}

void AFighterPawn::CycleTargetLock()
{
	TArray<AAIShip*> Hostiles;
	const EShipFaction HostileSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
	if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
	{
		for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetFactionShips(HostileSide))
		{
			AAIShip* Ship = Ptr.Get();
			if (Ship && !Ship->bDestroyed && !Ship->bEscaped && !Ship->bArriving && !Ship->bCutsceneShip)
			{
				Hostiles.Add(Ship);
			}
		}
	}
	else
	{
		for (TActorIterator<AAIShip> It(GetWorld()); It; ++It)
		{
			if (!It->bDestroyed && !It->bEscaped && !It->bArriving && !It->bCutsceneShip && It->Faction != CurrentFaction)
			{
				Hostiles.Add(*It);
			}
		}
	}
	if (Hostiles.Num() == 0)
	{
		LockedTarget.Reset();
		return;
	}
	// Best first. Each further tap steps on to the next one. After a short pause the
	// next tap starts over from whatever the pilot is now looking at.
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	const FVector MyLoc = GetActorLocation();
	const float NearbySq = FMath::Square(Cfg.TargetCycleNearbyRange);
	TArray<TPair<float, AAIShip*>> Ranked;
	int32 NearbyCount = 0;
	for (AAIShip* Ship : Hostiles)
	{
		Ranked.Emplace(TargetScore(*Ship), Ship);
		if (FVector::DistSquared(MyLoc, Ship->GetActorLocation()) <= NearbySq) ++NearbyCount;
	}
	Ranked.Sort([](const TPair<float, AAIShip*>& A, const TPair<float, AAIShip*>& B) { return A.Key < B.Key; });
	Ranked.SetNum(FMath::Min(Ranked.Num(), FMath::Clamp(NearbyCount, Cfg.TargetCycleMinCount, Cfg.TargetCycleMaxCount)));

	AAIShip* Current = LockedTarget.Get();
	if (LockCycleTimer <= 0.f) RecentLocks.Reset();
	LockCycleTimer = 1.8f;
	if (Current) RecentLocks.AddUnique(Current);
	auto NextFresh = [&]() -> AAIShip*
	{
		for (const auto& Entry : Ranked)
			if (!RecentLocks.Contains(Entry.Value)) return Entry.Value;
		return nullptr;
	};
	AAIShip* Next = NextFresh();
	if (!Next)
	{
		// Every candidate has had a turn, so wrap around.
		RecentLocks.Reset();
		if (Current) RecentLocks.Add(Current);
		Next = NextFresh();
	}
	if (Next)
	{
		LockedTarget = Next;
		RecentLocks.AddUnique(Next);
	}
}

// Lower is better: distance, stretched by how far the ship sits from the line of sight.
float AFighterPawn::TargetScore(const AAIShip& Ship) const
{
	const FVector Here = GetActorLocation();
	const FVector To = Ship.GetActorLocation() - Here;
	const FVector Look = bHasMouseAim ? (WorldAimPoint - Here).GetSafeNormal2D() : GetActorForwardVector();
	const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal2D(), Look), -1., 1.)));
	float Score = (To.Size() + 2500.f) * (1.f + 5.f * FMath::Square(Angle / 60.f));
	// Pointing straight at a ship beats a closer one off to the side.
	if (bHasMouseAim)
	{
		const bool bUnderCursor = CameraStyle == ECameraStyle::Tactical25D
			? FVector::Dist2D(WorldAimPoint, Ship.GetActorLocation()) < FMath::Max(2200.f, Ship.GetShipLengthCm() * .6f)
			: FMath::PointDistToSegment(Ship.GetActorLocation(), Here, Here + (WorldAimPoint - Here).GetSafeNormal() * 90000.)
				< FMath::Max(900.f, Ship.GetShipLengthCm() * .6f);
		if (bUnderCursor) Score *= .2f;
	}
	return Score;
}

float AFighterPawn::GetActiveProjectileSpeed() const
{
	if (ActiveWeaponMode == EPilotWeaponMode::Beam || ActiveWeaponMode == EPilotWeaponMode::Bolt)
	{
		return ProjectileSpeed * 1.32f;
	}
	if (ActiveWeaponMode == EPilotWeaponMode::Rockets)
	{
		return ProjectileSpeed * 1.15f;
	}
	return ProjectileSpeed;
}

FVector AFighterPawn::GetAimWorldPointForHUD() const
{
	FVector Conv = GetActorLocation() + GetActorForwardVector() * 18000.f;
	GetAimDirection(&Conv);
	return Conv;
}

FVector AFighterPawn::ComputeLeadPoint(const AAIShip* Target) const
{
	if (!Target)
	{
		return GetActorLocation() + GetActorForwardVector() * 18000.f;
	}
	if (HasTwinLaser() && ActiveWeaponMode == EPilotWeaponMode::Pulse) return Target->GetActorLocation();
	return FlightCombat::Intercept(GetActorLocation(), Target->GetActorLocation(), Target->GetVelocityVector(), GetActiveProjectileSpeed());
}

FVector AFighterPawn::GetAimDirection(FVector* OutConvergencePoint) const
{
	FVector Dir = GetActorForwardVector();
	Dir.Z = 0.f;
	Dir.Normalize();
	FVector Point = GetActorLocation() + Dir * 22000.f;
	Point.Z = 0.f;

	if (bHasMouseAim && CameraStyle == ECameraStyle::ActionChase)
	{
		Dir = (WorldAimPoint - GetActorLocation()).GetSafeNormal();
		if (OutConvergencePoint) *OutConvergencePoint = WorldAimPoint;
		return Dir;
	}
	if (bHasMouseAim && CameraStyle == ECameraStyle::Tactical25D)
	{
		const FVector ToMouse = WorldAimPoint - GetActorLocation();
		if (ToMouse.Size2D() > 300.f)
		{
			// A fixed cursor should stay on target even during a turn or a boost.
			Dir = ToMouse.GetSafeNormal();
			Point = GetActorLocation() + Dir * FMath::Max(ToMouse.Size(), ShipLengthCm * 1.1);
		}
		if (OutConvergencePoint) *OutConvergencePoint = Point;
		return Dir;
	}

	// Keep the lock cone in yaw so a dive does not break vertical aim.
	FVector Lead = Point;
	if (const AAIShip* Target = LockedTarget.Get(); Target && !Target->bDestroyed)
	{
		Lead = ComputeLeadPoint(Target);
	}
	else if (TActorIterator<ATargetShip> Practice(GetWorld()); Practice && !Practice->bDestroyed)
	{
		Lead = Practice->GetActorLocation();
	}
	const FVector ToLead = Lead - GetActorLocation();
	if (FVector::DotProduct(Dir, ToLead.GetSafeNormal2D()) > FMath::Cos(FMath::DegreesToRadians(12.f)))
	{
		Dir = ToLead.GetSafeNormal();
		Point = Lead;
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
		DoubleFireTimer = FSpaceGameConfig::Get().PlayerDoubleFireDuration;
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

	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	FLinearColor BoltColor = CurrentFaction == EShipFaction::Katuri
		? FLinearColor(0.005f, 0.67f, 1.0f)
		: FLinearColor(1.0f, 0.42f, 0.14f);
	float ShotSpeed = ProjectileSpeed;
	float ShotDamage = Cfg.PlayerPrimaryDamage;
	float BoltScale = 1.08f;
	EShotStyle Style = EShotStyle::Cannon;
	FName WeaponCue = TEXT("Cannon");

	if (ActiveWeaponMode == EPilotWeaponMode::Beam)
	{
		Style = EShotStyle::Beam;
		BoltColor = FLinearColor(0.24f, 0.065f, 1.0f);
		ShotSpeed = ProjectileSpeed * 1.32f;
		ShotDamage = Cfg.PlayerBeamDamage;
		BoltScale = 1.28f;
		WeaponCue = TEXT("PlasmaFire");
		BeamAmmo = FMath::Max(0, BeamAmmo - 1);
	}
	else if (ActiveWeaponMode == EPilotWeaponMode::Bolt)
	{
		Style = EShotStyle::Ion;
		BoltColor = FLinearColor(1.0f, 0.55f, 0.008f);
		ShotSpeed = ProjectileSpeed * 1.32f;
		ShotDamage = Cfg.PlayerBoltDamage;
		BoltScale = 1.48f;
		WeaponCue = TEXT("Ion");
		BoltAmmo = FMath::Max(0, BoltAmmo - 1);
	}
	else if (ActiveWeaponMode == EPilotWeaponMode::Rockets)
	{
		BoltColor = FLinearColor(1.0f, 0.30f, 0.06f);
		ShotSpeed = ProjectileSpeed * 1.15f;
		ShotDamage = Cfg.PlayerRocketDamage;
		BoltScale = 1.32f;
		Style = EShotStyle::Rocket;
		WeaponCue = TEXT("Rocket");
		RocketAmmo = FMath::Max(0, RocketAmmo - 1);
	}
	ShotDamage *= GunScale();

	FVector ConvPoint;
	const FVector AimDir = GetAimDirection(&ConvPoint);
	if (HasTwinLaser() && ActiveWeaponMode == EPilotWeaponMode::Pulse)
	{
		const float LaserDmg = Cfg.TwinLaserPilotDamage;
		FlightCombat::FireTwinLaser(*HullMesh, ConvPoint, DoubleFireTimer > 0.f ? LaserDmg * 2.f : LaserDmg, true);
		return;
	}
	if (UsesHeat())
	{
		ShotIdle = 0.f;
		Heat = FMath::Min(1.f, Heat + Cfg.PlayerHeatPerShot);
		if (Heat >= 1.f && !bOverheated)
		{
			bOverheated = true;
			UBattleAudio::PlayLocal(GetWorld(), TEXT("BoostEmpty"), .3f);
		}
		if (ChargedShots > 0)
		{
			--ChargedShots;
			ShotDamage *= Cfg.PlayerVentDamage;
			BoltScale *= 1.35f;
			BoltColor = FLinearColor(.16f, 1.f, .78f);
		}
	}
	ReticleBloom = FMath::Min(15.f,ReticleBloom+5.f);
    AddCameraKick(-AimDir, Style == EShotStyle::Cannon ? 16.f : Style == EShotStyle::Beam ? 60.f : Style == EShotStyle::Ion ? 120.f : 90.f);
    const int32 TandemCount = DoubleFireTimer > 0.f ? 2 : 1;

	auto SpawnAt = [this, World, ConvPoint, AimDir, BoltColor, ShotSpeed, ShotDamage, BoltScale, Style, TandemCount](const FVector& Origin, const FVector& FallbackDir)
	{
		FVector Dir = (ConvPoint - Origin).GetSafeNormal();
		if (Dir.IsNearlyZero() || FVector::DotProduct(Dir, FallbackDir) < 0.7f)
		{
			Dir = FallbackDir.GetSafeNormal();
		}
		ASpaceEffectActor::SpawnMuzzleFlash(World, Origin + Dir * 140.f, Dir, BoltColor, 1.05f * BoltScale, Style, Velocity);
		for (int32 T = 0; T < TandemCount; ++T)
		{
			FActorSpawnParameters Params;
			Params.Owner = this;
			Params.Instigator = this;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector SpawnLoc = Origin + Dir * (180.f + T * 420.f);
			if (AFighterProjectile* Bolt = World->SpawnActor<AFighterProjectile>(
				AFighterProjectile::StaticClass(), SpawnLoc, Dir.Rotation(), Params))
			{
				Bolt->InitProjectile(this, Dir * ShotSpeed, BoltColor, CurrentFaction, ShotDamage, BoltScale, Style);
				if (Style == EShotStyle::Rocket)
				{
					AAIShip* Lock = LockedTarget.Get();
                    if (Lock && (Lock->bDestroyed || Lock->bArriving || FVector::DotProduct(GetActorForwardVector(),
                        (Lock->GetActorLocation()-Origin).GetSafeNormal()) < .9063078)) Lock = nullptr;
                    Bolt->ConfigureRound(EFlightRound::Rocket, Lock);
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

	// The first shots of a burst stand out. Sustained fire sits back in the mix.
	BurstShots = WeaponCue == TEXT("Cannon") ? BurstShots + 1 : 0;
	BurstIdle = 0.f;
	UBattleAudio::PlayLocal(World, WeaponCue, BurstShots > 3 ? 0.30f : 0.38f);
}

void AFighterPawn::FireSalvo()
{
	UWorld* World = GetWorld();
	if (!World || bDestroyed) return;

	FVector ConvPoint;
	const FVector AimDir = GetAimDirection(&ConvPoint);
	const FLinearColor SalvoColor(1.0f, 0.015f, 0.57f);

	auto SpawnHeavy = [this, World, ConvPoint, AimDir, SalvoColor](const FVector& Origin, const FVector& FallbackDir)
	{
		FVector Dir = (ConvPoint - Origin).GetSafeNormal();
		if (Dir.IsNearlyZero() || FVector::DotProduct(Dir, FallbackDir) < 0.7f)
		{
			Dir = FallbackDir.GetSafeNormal();
		}
		ASpaceEffectActor::SpawnMuzzleFlash(World, Origin + Dir * 180.f, Dir, SalvoColor, 1.5f, EShotStyle::Salvo, Velocity);
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.Instigator = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AFighterProjectile* Bolt = World->SpawnActor<AFighterProjectile>(
			AFighterProjectile::StaticClass(), Origin + Dir * 220.f, Dir.Rotation(), Params))
		{
			Bolt->InitProjectile(this, Dir * (ProjectileSpeed * 1.15f),
			                     SalvoColor, CurrentFaction, FSpaceGameConfig::Get().PlayerSalvoDamage * GunScale(), 1.95f, EShotStyle::Salvo);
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
	AddCameraKick(-AimDir, 420.f);
    ReticleBloom = 12.f;
	UBattleAudio::PlayLocal(GetWorld(), TEXT("SalvoFire"), 0.46f);
}

// Half loop with a roll back upright. The hull flies the loop while the actor
// turns underneath it, so cameras, navigation and altitude limits stay level.
void AFighterPawn::StartFlip()
{
	if (IsFlipping()) return;
	if (FlipCooldownTimer > 0.f)
	{
		UBattleAudio::PlayLocal(GetWorld(), TEXT("BoostEmpty"), .14f, .3f);
		return;
	}
	FlipTime = 0.f;
	FlipStartYaw = GetActorRotation().Yaw;
	FlipStartVelocity = Velocity;
	FlipSide = CurrentStrafe < 0.f ? -1.f : 1.f;
	SalvoPrep = 0.f;
	UBattleAudio::PlayLocal(GetWorld(), TEXT("Boost"), .30f, .4f, 1.12f);
	UBattleAudio::PlayLocal(GetWorld(), TEXT("AltitudeShift"), .18f, .35f, 1.2f);
	if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
		FX->EmitRcsJet(GetActorLocation()+GetActorForwardVector()*HullHalfExtents.X*.7f, -FVector::UpVector, 1.6f);
	AddCameraShake(60.f);
}

void AFighterPawn::CancelFlip()
{
	FlipTime = -1.f;
	HullMesh->SetRelativeLocation(FVector::ZeroVector);
}

void AFighterPawn::TickFlip(float Dt)
{
	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	FlipTime += Dt;
	const float T = FMath::Clamp(FlipTime / Cfg.PlayerFlipDuration, 0.f, 1.f);
	const FRotator Entry(0.f, FlipStartYaw, 0.f);
	const FVector Ahead = Entry.Vector();

	// Brake through the top of the loop and leave at full speed the other way.
	Velocity = FMath::Lerp(FlipStartVelocity, -Ahead * MaxSpeed, FMath::SmoothStep(.15f, 1.f, T));
	Velocity.Z = 0.f;
	SetActorRotation(FRotator(0.f, FlipStartYaw + FlipSide * 180.f * FMath::SmoothStep(.35f, 1.f, T), 0.f));
	if (T >= 1.f)
	{
		SetActorRotation(FRotator(0.f, FlipStartYaw + 180.f, 0.f));
		CancelFlip();
		FlipCooldownTimer = Cfg.PlayerFlipCooldown;
		VisualBankDeg = VisualPitchDeg = CurrentStrafe = 0.f;
		HullMesh->SetRelativeRotation(FRotator::ZeroRotator);
		MirrorCursorAhead();
		return;
	}

	const float Loop = PI * FMath::SmoothStep(0.f, .82f, T);
	const float Roll = FlipSide * PI * FMath::SmoothStep(.5f, 1.f, T);
	const double Radius = FMath::Max(950.f, ShipLengthCm * .75f);
	// Positive rotation about -Y lifts the nose. Roll about the hull's own axis.
	const FQuat Pose = Entry.Quaternion() * FQuat(-FVector::RightVector, Loop) * FQuat(FVector::ForwardVector, Roll);
	const FVector Offset = Ahead * (Radius * FMath::Sin(Loop)) + FVector::UpVector * (Radius * 1.5 * FMath::Sin(PI * T));
	const FQuat ToActor = GetActorQuat().Inverse();
	HullMesh->SetRelativeLocationAndRotation(ToActor.RotateVector(Offset), ToActor * Pose);
}

// Tactical steering follows an absolute point. Without this the ship would
// swing straight back to a cursor left behind by the turn.
void AFighterPawn::MirrorCursorAhead()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	const USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
	if (!PC || CameraStyle != ECameraStyle::Tactical25D || (Menu && !Menu->IsMouseAimEnabled())) return;
	FVector2D Ship;
	float X = 0.f, Y = 0.f;
	int32 W = 0, H = 0;
	PC->GetViewportSize(W, H);
	if (W < 100 || H < 100 || !PC->GetMousePosition(X, Y) ||
	    !PC->ProjectWorldLocationToScreen(GetActorLocation(), Ship)) return;
	FVector2D Reach = FVector2D(X, Y) - Ship;
	// Tactical view is north-up: world +X is up the screen and +Y is right.
	const FVector Nose = GetActorForwardVector();
	const FVector2D Heading(Nose.Y, -Nose.X);
	if (FVector2D::DotProduct(Reach, Heading) > 0.) return;
	Reach = Heading * FMath::Max(Reach.Size(), H * .18);
	const FVector2D Goal(FMath::Clamp(Ship.X + Reach.X, 24., W - 24.), FMath::Clamp(Ship.Y + Reach.Y, 24., H - 24.));
	PC->SetMouseLocation(FMath::RoundToInt(Goal.X), FMath::RoundToInt(Goal.Y));
}

// Degrees the chase cursor asks the nose to climb (+) or dive (-). Everything from the
// horizon down to the middle of the screen counts as level, so resting there holds
// altitude. The nose levels out as the ship reaches the edge of its altitude band.
float AFighterPawn::GetNosePitch() const
{
	if (!bHasMouseAim || CameraStyle != ECameraStyle::ActionChase || !Camera) return 0.f;
	const FVector Here = GetActorLocation();
	const FVector Middle = Camera->GetComponentLocation() + Camera->GetForwardVector() * 36000.;
	const float Centre = (Middle - Here).Rotation().Pitch;
	const float Aim = (WorldAimPoint - Here).Rotation().Pitch;
	const float High = FMath::Max(Centre, 0.f) + 1.5f, Low = FMath::Min(Centre, 0.f) - 2.f;
	const float Beyond = Aim > High ? Aim - High : Aim < Low ? Aim - Low : 0.f;
	const float Room = FlightCombat::GetPilotAltitude() - Here.Z * FMath::Sign(Beyond);
	return FMath::Clamp(Beyond * FSpaceGameConfig::Get().PlayerNoseClimb, -32.f, 32.f) * FMath::Clamp(Room / 900.f, 0.f, 1.f);
}

void AFighterPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Dt = FMath::Min(DeltaTime, 0.05f);

	FireTimer = FMath::Max(0.f, FireTimer - Dt);
	UpdateHeat(Dt);
	SalvoTimer = FMath::Max(0.f, SalvoTimer - Dt);
	HitMarkerTimer = FMath::Max(0.f, HitMarkerTimer - Dt);
	KillMarkerTimer = FMath::Max(0.f, KillMarkerTimer - Dt);
	DamageFlashTimer = FMath::Max(0.f, DamageFlashTimer - Dt);
	DoubleFireTimer = FMath::Max(0.f, DoubleFireTimer - Dt);
	PickupBannerTimer = FMath::Max(0.f, PickupBannerTimer - Dt);
	FlipCooldownTimer = FMath::Max(0.f, FlipCooldownTimer - Dt);
	LockCycleTimer = FMath::Max(0.f, LockCycleTimer - Dt);
	TimeSinceHit += Dt;
	TimeSinceBoost += Dt;
    StrafeTapTimer -= Dt;
    BoostKick -= Dt;
    LockAcquireTimer = FMath::Max(0.f,LockAcquireTimer-Dt);
    if (LockedTarget.IsValid() && LastLock != LockedTarget) LockAcquireTimer = .18f;
    LastLock = LockedTarget;
    BreakMarker = FMath::Max(0.f,BreakMarker-Dt);
    ReticleBloom = FMath::Max(0.f,ReticleBloom-18.f*Dt);
    HullFlash = FMath::Max(0.f,HullFlash-Dt/.18f);
    HullMesh->SetCustomPrimitiveDataVector4f(4,FVector4f(1.f-CurrentHull/FMath::Max(1.f,MaxHull),HullFlash,0.f,0.f));

	if (bCutsceneControl || bDestroyed)
	{
		UpdateDriveAudio(Dt);
		UpdateExhaustVisuals(0.4f, false);
		return;
	}

	if (CurrentHull < MaxHull*.3f) UBattleAudio::PlayLocal(GetWorld(), TEXT("LowHullWarn"), .15f, 3.6f); // The heartbeat does the rest.
    if (BurstShots && (BurstIdle += Dt) > .26f)
    {
        if (BurstShots > 5) UBattleAudio::PlayLocal(GetWorld(), TEXT("CannonTail"), .22f);
        BurstShots = 0;
    }
    if (SalvoPrep > 0 && (SalvoPrep -= Dt) <= 0) FireSalvo();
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

	const FSpaceGameConfig& Cfg = FSpaceGameConfig::Get();
	const float Recharge = RefitScale(TEXT("recharge"));
	const float RegenDelay = Cfg.PlayerShieldRegenDelay / Recharge;
	if (TimeSinceHit >= RegenDelay && CurrentShield < MaxShield)
	{
		if (TimeSinceHit - Dt < RegenDelay && CurrentShield < MaxShield * 0.75f)
		{
			UBattleAudio::PlayLocal(GetWorld(), TEXT("Recharge"), 0.14f);
		}
		CurrentShield = FMath::Min(MaxShield, CurrentShield + Cfg.PlayerShieldRegenPerSec * Recharge * Dt);
	}

	EnsureValidTarget();

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;

	USpaceMenuSubsystem* Menu = USpaceMenuSubsystem::Get(GetWorld());
	auto ActionDown = [PC, Menu](EFlightAction Action, FKey FallbackA, FKey FallbackB = EKeys::Invalid) -> bool
	{
		if (Menu) return Menu->IsActionDown(*PC, Action);
		return PC->IsInputKeyDown(FallbackA) || (FallbackB.IsValid() && PC->IsInputKeyDown(FallbackB));
	};
	auto ActionPressed = [PC, Menu](EFlightAction Action, FKey FallbackA, FKey FallbackB = EKeys::Invalid) -> bool
	{
		if (Menu) return Menu->WasActionPressed(*PC, Action);
		return PC->WasInputKeyJustPressed(FallbackA) || (FallbackB.IsValid() && PC->WasInputKeyJustPressed(FallbackB));
	};

	if (ActionPressed(EFlightAction::ToggleCamera, EKeys::C)) ToggleCameraStyle();
	if (PC->WasInputKeyJustPressed(EKeys::N) || PC->WasInputKeyJustPressed(EKeys::Gamepad_LeftThumbstick)) CycleRadarZoomMode();
	if (PC->WasInputKeyJustPressed(EKeys::F1)) SelectWeaponMode(EPilotWeaponMode::Pulse);
	if (PC->WasInputKeyJustPressed(EKeys::F2)) SelectWeaponMode(EPilotWeaponMode::Beam);
	if (PC->WasInputKeyJustPressed(EKeys::F3)) SelectWeaponMode(EPilotWeaponMode::Bolt);
	if (PC->WasInputKeyJustPressed(EKeys::F4)) SelectWeaponMode(EPilotWeaponMode::Rockets);
	static const FKey OrderKeys[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four};
	static const FKey OrderPads[] = {EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_DPad_Left};
	for (int32 I = 0; I < 4; ++I)
		if (PC->WasInputKeyJustPressed(OrderPads[I]) ||
			(PC->WasInputKeyJustPressed(OrderKeys[I]) && !(Menu && Menu->IsKeyBoundToAnyAction(OrderKeys[I])))) OrderWings(I);
	if (ActionPressed(EFlightAction::CycleWeaponNext, EKeys::F)) CycleWeaponMode(1);
	if (ActionPressed(EFlightAction::CycleWeaponPrev, EKeys::Z)) CycleWeaponMode(-1);
	const bool bUnboundMiddleClick = PC->WasInputKeyJustPressed(EKeys::MiddleMouseButton) &&
		(!Menu || !Menu->IsKeyBoundToAnyAction(EKeys::MiddleMouseButton));
	if (ActionPressed(EFlightAction::TargetLock, EKeys::Tab, EKeys::T) || bUnboundMiddleClick)
	{
		CycleTargetLock();
		if (LockedTarget.IsValid()) UBattleAudio::PlayLocal(GetWorld(), TEXT("TargetLock"), 0.19f);
	}
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollUp) && CameraStyle == ECameraStyle::Tactical25D)
	{
		TacticalZoomScale = FMath::Clamp(TacticalZoomScale - 0.10f, 0.65f, 2.20f);
		if (Menu) Menu->SetTacticalZoomScale(TacticalZoomScale, false);
		else ApplyCameraStyle();
	}
	if (PC->WasInputKeyJustPressed(EKeys::MouseScrollDown) && CameraStyle == ECameraStyle::Tactical25D)
	{
		TacticalZoomScale = FMath::Clamp(TacticalZoomScale + 0.10f, 0.65f, 2.20f);
		if (Menu) Menu->SetTacticalZoomScale(TacticalZoomScale, false);
		else ApplyCameraStyle();
	}
	if (!GetWorld()->GetAuthGameMode<AMissionOneGameMode>())
	{
		if (PC->WasInputKeyJustPressed(EKeys::LeftBracket)) CycleShip(-1);
		if (PC->WasInputKeyJustPressed(EKeys::RightBracket)) CycleShip(1);
	}

	if (ActionPressed(EFlightAction::Flip, EKeys::X)) StartFlip();

	// One owner per axis: the mouse turns the nose and aims, the keys only slide.
	// Without mouse aim the same two keys steer, since nothing else could.
	const bool bPad = Gamepad::IsActive();
	const bool bAllowMouseAim = bPad || !Menu || Menu->IsMouseAimEnabled();
	const float SideKeys = float(ActionDown(EFlightAction::TurnRight, EKeys::D, EKeys::Right))
		- float(ActionDown(EFlightAction::TurnLeft, EKeys::A, EKeys::Left));
	float KeyYaw = bAllowMouseAim ? 0.f : SideKeys;
	float Slide = bPad ? float(Gamepad::Stick(*PC, false).X) : bAllowMouseAim ? SideKeys : 0.f;

	float MouseX = 0.f, MouseY = 0.f;
	bHasMouseAim = false;
	TOptional<FVector2D> Virtual = ReviewCursor;
	if (bPad && ReadPadAim(*PC, Dt)) Virtual = PadCursor;
	int32 ViewW = 0, ViewH = 0;
	PC->GetViewportSize(ViewW, ViewH);
	const bool bHeadless = Virtual.IsSet() && (ReviewCursor.IsSet() || ViewW <= 0);
	if (bHeadless) { ViewW = 1600; ViewH = 900; }
	auto ReadCursor = [&]()
	{
		if (!Virtual.IsSet()) return PC->GetMousePosition(MouseX, MouseY);
		// Headless checks have no viewport, so place the cursor on a virtual 1600x900 one.
		MouseX = Virtual->X * ViewW;
		MouseY = Virtual->Y * ViewH;
		return true;
	};
	auto CursorRay = [&](FVector& Origin, FVector& Dir)
	{
		if (!bHeadless) return PC->DeprojectScreenPositionToWorld(MouseX, MouseY, Origin, Dir);
		const double Reach = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView * .5f));
		Origin = Camera->GetComponentLocation();
		Dir = (Camera->GetForwardVector() + Camera->GetRightVector() * ((Virtual->X * 2. - 1.) * Reach)
			+ Camera->GetUpVector() * ((1. - Virtual->Y * 2.) * Reach * 9. / 16.)).GetSafeNormal();
		return true;
	};
	if (bPad && CameraStyle == ECameraStyle::Tactical25D) bHasMouseAim = true; // ReadPadAim has set the aim point.
	else if (bAllowMouseAim && CameraStyle == ECameraStyle::Tactical25D && ReadCursor())
	{
		AimCursorScreen = FVector2D(MouseX, MouseY);
		FVector RayOrigin, RayDir;
		if (CursorRay(RayOrigin, RayDir) && FMath::Abs(RayDir.Z) > 0.001f)
		{
			const float T = -RayOrigin.Z / RayDir.Z;
			if (T > 0.f)
			{
				WorldAimPoint = RayOrigin + RayDir * T;
				// Preserve where the mouse points on screen. Under a ship or its
				// lead marker, intersect the ray at that height instead of Z=0.
				double Best = FMath::Square(1150.);
				auto MatchHeight = [&](const FVector& Point)
				{
					const FVector Hit = RayOrigin + RayDir * ((Point.Z - RayOrigin.Z) / RayDir.Z);
					const double Error = FVector::DistSquared(Hit, Point);
					if (Error < Best)
					{
						Best = Error;
						WorldAimPoint = Hit;
					}
				};
				const EShipFaction HostileSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
				if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
				{
					for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetFactionShips(HostileSide))
					{
						if (const AAIShip* Ship = Ptr.Get(); Ship && !Ship->bDestroyed && !Ship->bArriving && !Ship->bEscaped)
						{
							MatchHeight(Ship->GetActorLocation());
							MatchHeight(ComputeLeadPoint(Ship));
						}
					}
				}
				bHasMouseAim = true;
			}
		}
	}
	else if (bAllowMouseAim && CameraStyle == ECameraStyle::ActionChase && ReadCursor())
	{
		const int32 VPW = ViewW;
		AimCursorScreen = FVector2D(MouseX, MouseY);
		if (VPW > 0)
		{
			const float NormX = (MouseX - VPW * 0.5f) / FMath::Max(1.f, VPW * 0.35f);
			const float Deadzone = 0.08f;
			if (FMath::Abs(NormX) > Deadzone)
			{
				const float Sign = FMath::Sign(NormX);
				const float Mag = FMath::Clamp((FMath::Abs(NormX) - Deadzone) / (1.f - Deadzone), 0.f, 1.f);
				KeyYaw = Sign * Mag;
			}
			FVector RayOrigin, RayDir;
			if (CursorRay(RayOrigin, RayDir))
			{
				// Fire where the cursor points. Converge on a hull or lead marker beneath it.
				WorldAimPoint = RayOrigin + RayDir * 36000.;
				double Best = FMath::Cos(FMath::DegreesToRadians(bPad ? 5. : 2.2));
				bPadOnTarget = false;
				auto Snap = [&](const FVector& Point)
				{
					const double Match = FVector::DotProduct(RayDir, (Point - RayOrigin).GetSafeNormal());
					if (Match > Best && FVector::DotProduct(Point - GetActorLocation(), GetActorForwardVector()) > 0.)
					{
						Best = Match;
						WorldAimPoint = Point;
						bPadOnTarget = bPad;
					}
				};
				const EShipFaction HostileSide = CurrentFaction == EShipFaction::Katuri ? EShipFaction::Terran : EShipFaction::Katuri;
				if (const UCombatRegistrySubsystem* Reg = UCombatRegistrySubsystem::Get(GetWorld()))
					for (const TWeakObjectPtr<AAIShip>& Ptr : Reg->GetFactionShips(HostileSide))
						if (const AAIShip* Ship = Ptr.Get(); Ship && !Ship->bDestroyed && !Ship->bArriving && !Ship->bEscaped)
							Snap(ComputeLeadPoint(Ship));
				bHasMouseAim = true;
			}
		}
	}

	float TurnVisualSign = KeyYaw;
	const float YawBefore = GetActorRotation().Yaw;
	if (IsFlipping())
	{
		TurnVisualSign = Slide = 0.f;
	}
	else if (!FMath::IsNearlyZero(KeyYaw))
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

	// Carry momentum round with the nose, so the ship goes where it points.
	if (!IsFlipping())
	{
		const float Turned = FMath::FindDeltaAngleDegrees(YawBefore, float(GetActorRotation().Yaw));
		Velocity = Velocity.RotateAngleAxis(Turned * Cfg.PlayerTurnGrip, FVector::UpVector);
	}

	// Independent horizontal speed budget.
	const bool bThrust = ActionDown(EFlightAction::Thrust, EKeys::W, EKeys::Up);
	const bool bBrake = ActionDown(EFlightAction::Brake, EKeys::S, EKeys::Down);
	const float Strafe = Slide;
	CurrentStrafe = FMath::FInterpTo(CurrentStrafe, Strafe, Dt, 12.f);

	// Tilt the mesh, keeping thrust and steering horizontal.
	int32 Lift = int32(ActionDown(EFlightAction::Climb, EKeys::E)) - int32(ActionDown(EFlightAction::Dive, EKeys::Q));
	if (Menu && Menu->IsElevationInverted()) Lift = -Lift;
	const float Height = GetActorLocation().Z;
	// In chase view forward flight follows the nose: point above or below the horizon
	// and the ship climbs or dives along that line. E/Q override it at any speed.
	const float NosePitch = IsFlipping() ? 0.f : GetNosePitch();
	const float ClimbRate = FMath::Max(1.f, FlightCombat::GetPilotClimbRate());
	const float Ahead = FMath::Max(0., FVector::DotProduct(Velocity, GetActorForwardVector()));
	const float FlyGoal = Lift ? 0.f : FMath::Clamp(Ahead * FMath::Sin(FMath::DegreesToRadians(NosePitch)) / ClimbRate, -1.f, 1.f);
	FlyLift = FMath::FInterpTo(FlyLift, FlyGoal, Dt, 9.f);
	if (FMath::Abs(FlyLift) < .004f) FlyLift = 0.f;
	const float NextHeight = FlightCombat::StepAltitude(Height, VerticalVelocity, Lift ? float(Lift) : FlyLift, Dt);
    VisualPitchDeg = FMath::FInterpTo(VisualPitchDeg, FMath::Clamp(VerticalVelocity*.0028f*(Lift ? 1.f : .3f) + NosePitch*.8f,-24.f,24.f), Dt, 10.f);
    if (Lift && Lift != LastLift)
    {
        UBattleAudio::PlayLocal(GetWorld(), TEXT("AltitudeShift"), .12f, .35f, Lift > 0 ? 1.12f : .86f);
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
            FX->EmitRcsJet(GetActorLocation()-FVector::UpVector*Lift*HullHalfExtents.Z, -FVector::UpVector*Lift, 1.f);
    }
    if (FMath::Abs(Slide) > .7f && FMath::Abs(LastStrafe) <= .7f && StrafeTapTimer <= 0)
    {
        StrafeTapTimer = .55f;
        const FVector Side = GetActorRightVector()*FMath::Sign(Slide);
        UBattleAudio::PlayLocal(GetWorld(), TEXT("StrafePuff"), .14f, .24f);
        if (auto* FX = GetWorld()->GetSubsystem<UBattleVFX>())
            FX->EmitRcsJet(GetActorLocation()-Side*HullHalfExtents.Y, -Side, 1.25f);
    }
    LastLift = Lift;
    LastStrafe = Slide;
	const float TargetBank = FMath::Clamp(TurnVisualSign * 28.f + CurrentStrafe * Cfg.StrafeBankDeg, -34.f, 34.f);
	VisualBankDeg = FMath::FInterpTo(VisualBankDeg, TargetBank, Dt, 8.f);
	if (!IsFlipping()) HullMesh->SetRelativeRotation(FRotator(VisualPitchDeg, 0.f, VisualBankDeg));

	const bool bBoostKey = ActionDown(EFlightAction::Boost, EKeys::LeftShift, EKeys::RightShift);
	if (bBoostKey && !bBoostKeyWasDown) bBoostLatched = !bBoostLatched;
	bBoostKeyWasDown = bBoostKey;
	const USpaceMenuSubsystem* Settings = USpaceMenuSubsystem::Get(GetWorld());
	const bool bToggle = Settings && Settings->IsBoostToggled();
	if (!bToggle || CurrentBoost <= 2.f) bBoostLatched = false; // An empty tank ends a toggled boost.
	const bool bWantsBoost = bToggle ? bBoostLatched : bBoostKey;
	if (!bWantsBoost || CurrentBoost >= MaxBoost*.2f) bBoostEmpty = false;
    if (bWantsBoost && !bBoostEmpty && CurrentBoost <= 2.f)
    {
        bBoostEmpty = true;
        UBattleAudio::PlayLocal(GetWorld(), TEXT("BoostEmpty"), .18f);
    }
    const bool bIgnite = !bBoosting && bWantsBoost && CurrentBoost > 2.f && !bBoostEmpty;
    bBoosting = bWantsBoost && CurrentBoost > 2.f && !bBoostEmpty;
    if (bIgnite)
    {
        Velocity += GetActorForwardVector()*1650.f;
        AddCameraShake(45.f);
        BoostKick = .22f;
    }
	if (bBoosting)
	{
		CurrentBoost = FMath::Max(0.f, CurrentBoost - Cfg.PlayerBoostDrainPerSec / RefitScale(TEXT("boost")) * Dt);
		TimeSinceBoost = 0.f;
	}
	else if (TimeSinceBoost >= Cfg.PlayerBoostRegenDelay && CurrentBoost < MaxBoost)
	{
		CurrentBoost = FMath::Min(MaxBoost, CurrentBoost + Cfg.PlayerBoostRegenPerSec * Dt);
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

	if (IsFlipping()) TickFlip(Dt);

	FHitResult MoveHit;
	AddActorWorldOffset(Velocity * Dt + FVector(0, 0, NextHeight - Height), true, &MoveHit);
	if (MoveHit.bBlockingHit)
	{
		Velocity = FVector::VectorPlaneProject(Velocity, MoveHit.Normal) * 0.45f;
		Velocity.Z = 0.f;
	}

	// Subtle dynamic FOV kick during boost + decaying camera shake offset.
	if (Camera)
	{
		const float BaseFOV = CameraStyle == ECameraStyle::Tactical25D ? 62.f : 74.f;
		Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, BaseFOV + (bBoosting ? BoostKick > 0 ? 9.f : 6.5f : 0.f), Dt, bBoosting ? 11.f : 5.5f));
	}
	if (CameraBoom)
	{
		const bool bChase = CameraStyle == ECameraStyle::ActionChase;
        FVector Lead = Velocity*.26f + (bHasMouseAim ? (WorldAimPoint-GetActorLocation())*.14f : FVector::ZeroVector);
        Lead.Z = 0;
        CameraBoom->TargetOffset = bChase ? FVector::ZeroVector : FMath::VInterpTo(CameraBoom->TargetOffset,
            (Lead*Cfg.TacticalLookAhead).GetClampedToMaxSize(5800), Dt, 4.2f);
        CameraRollDeg = bChase ? FMath::FInterpTo(CameraRollDeg,FMath::Clamp(-VisualBankDeg*.13f,-4.2f,4.2f),Dt,6.f) : 0.f;
        Camera->SetRelativeRotation(FRotator(0,0,CameraRollDeg));
        if (bChase) CameraBoom->TargetArmLength = FMath::FInterpTo(CameraBoom->TargetArmLength,
            FMath::Max(6000.f,ShipLengthCm*3.5f)+(bBoosting ? 680.f : bBrake ? -320.f : 0.f),Dt,6.f);
		CameraBoom->TargetOffset.Z = -GetActorLocation().Z * (CameraStyle == ECameraStyle::Tactical25D ? .55 : .06);
		if (CameraStyle == ECameraStyle::ActionChase)
		{
			// Flatten the view away from the centre plane to keep the space ahead in frame.
			const float Ratio = GetActorLocation().Z / FMath::Max(1.f, FlightCombat::GetPilotAltitude());
			const float Pitch = ChasePitch + FMath::Abs(Ratio) * 2.5f;
			CameraBoom->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
		}
		// Critically damped enough to settle in about a third of a second.
		CameraKickSpeed += (CameraKick * -240.f - CameraKickSpeed * 24.f) * Dt;
		CameraKick += CameraKickSpeed * Dt;
		const FVector Kick = CameraBoom->GetComponentQuat().UnrotateVector(CameraKick);
		if (CameraShakeStrength > 1.f)
		{
			const FVector Jitter(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-0.5f, 0.5f));
			CameraBoom->SocketOffset = BaseSocketOffset + Kick + Jitter * CameraShakeStrength * (CameraStyle == ECameraStyle::Tactical25D ? 0.2f : 1.f);
			CameraShakeStrength = FMath::FInterpTo(CameraShakeStrength, 0.f, Dt, 10.f);
		}
		else
		{
			CameraShakeStrength = 0.f;
			CameraBoom->SocketOffset = BaseSocketOffset + Kick;
		}
	}

	const float BaseThrottle = bBoosting ? 1.0f : (bThrust ? 0.85f : (bBrake ? 0.08f : 0.35f));
	const float TargetThrottle = FMath::Abs(Strafe) > 0.1f ? FMath::Max(BaseThrottle, 0.62f) : BaseThrottle;
	CurrentThrottle = FMath::FInterpTo(CurrentThrottle, TargetThrottle, Dt, 8.f);
	UpdateDriveAudio(Dt);
	UpdateExhaustVisuals(IsFlipping() ? 1.f : CurrentThrottle, bBoosting || IsFlipping(), CurrentStrafe);
	if (IsFlipping()) return; // Guns stay cold until the nose comes round.

	if (ActionDown(EFlightAction::FirePrimary, EKeys::LeftMouseButton, EKeys::SpaceBar) && FireTimer <= 0.f)
	{
		FirePrimary();
		FireTimer = NextShotDelay();
	}
	if (ActionDown(EFlightAction::FireSalvo, EKeys::RightMouseButton) && SalvoTimer <= 0.f)
	{
		SalvoPrep = .09f;
		UBattleAudio::PlayLocal(GetWorld(), TEXT("SalvoCharge"), .24f);
        for (int32 I=0; I<2; ++I)
        {
            const FVector Tip = WeaponSockets.IsValidIndex(I) ? HullMesh->GetSocketLocation(WeaponSockets[I]) :
                GetActorLocation()+GetActorForwardVector()*HullHalfExtents.X+GetActorRightVector()*(I ? 240.f : -240.f);
            ASpaceEffectActor::SpawnMuzzleFlash(GetWorld(), Tip, GetActorForwardVector(), FLinearColor(1,.08f,.53f), 1.4f, EShotStyle::Cannon, Velocity);
        }
        SalvoTimer = SalvoCooldown;
	}
}
