#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "ShipCatalog.h"
#include "SpacePowerup.h"
#include "FighterPawn.generated.h"

class AAIShip;
class UAudioComponent;
class UCameraComponent;
class UPointLightComponent;
class USpringArmComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ECameraStyle : uint8
{
	Tactical25D UMETA(DisplayName = "Tactical 2.5D"),
	ActionChase UMETA(DisplayName = "Action Chase")
};

UENUM(BlueprintType)
enum class EPilotWeaponMode : uint8
{
	Pulse   UMETA(DisplayName = "Pulse"),
	Beam    UMETA(DisplayName = "Beam"),
	Bolt    UMETA(DisplayName = "Bolt"),
	Rockets UMETA(DisplayName = "Rockets")
};

UCLASS()
class SPACEFIGHTER_API AFighterPawn : public APawn
{
	GENERATED_BODY()

public:
	AFighterPawn();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> SceneRoot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ship")
	FName DefaultShipKey = FName(TEXT("vesper"));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ship")
	FString Callsign = TEXT("KFS Vengeance");
	int32 PilotHull = INDEX_NONE; // Index into PilotHulls::All, or none outside missions.
	float GunScale() const;
	float Heat = 0.f;           // Of the pulse gun, 0-1.
	bool bOverheated = false;
	int32 ChargedShots = 0;     // Left from a well-timed vent.
	float VentFlash = 0.f;
	float ShotIdle = 10.f;      // Seconds since the last pulse shot.
	bool UsesHeat() const;
	float NextShotDelay() const;
	void UpdateHeat(float Dt);
	TArray<FName> Refits; // Applied in ApplyConfig, see PilotRefits.h.
	float RefitScale(const TCHAR* Key) const;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	ECameraStyle CameraStyle = ECameraStyle::Tactical25D;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float ThrustAcceleration = 28500.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float StrafeAcceleration = 23500.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float BoostMultiplier = 1.60f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float PassiveDrag = 2.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float BrakeDrag = 7.20f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float MaxSpeed = 9000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float YawRateDeg = 165.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float FireCooldown = 0.14f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float SalvoCooldown = 1.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float ProjectileSpeed = 30000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxShield = 260.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxHull = 200.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentShield = 260.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentHull = 200.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float MaxBoost = 100.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentBoost = 100.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bDestroyed = false;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapons")
	EPilotWeaponMode ActiveWeaponMode = EPilotWeaponMode::Pulse;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapons")
	int32 BeamAmmo = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapons")
	int32 BoltAmmo = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapons")
	int32 RocketAmmo = 0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Weapons")
	float DoubleFireTimer = 0.f;

	void ApplyPowerup(EPowerupType Type);
	double BounceOff(const FVector& Out, double Depth); // Leaves a rock and returns the impact speed.
	void ApplyContactKnockback(const FVector& AwayDir, float Speed);
	void SelectWeaponMode(EPilotWeaponMode Mode);
	void CycleWeaponMode(int32 Direction);
	void ResetWeaponLoadout();
	float GetActiveProjectileSpeed() const;
	FVector GetAimWorldPointForHUD() const;
	FVector GetHullHalfExtents() const { return HullHalfExtents; }
	FVector GetLastDamageDirection() const { return LastDamageDirection; }
	int32 GetRadarZoomMode() const { return RadarZoomMode; }
	void CycleRadarZoomMode() { RadarZoomMode = (RadarZoomMode + 1) % 4; }
	FString GetPickupBannerText() const { return PickupBannerText; }
	float GetPickupBannerTimer() const { return PickupBannerTimer; }
	FLinearColor GetPickupBannerColor() const { return PickupBannerColor; }

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void SetCutsceneControl(bool bInCutscene);

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void ToggleCameraStyle();
	void OrderWings(int32 Key); // 0 attack my target, 1 cover me, 2 form up, 3 fight freely.

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void SetCameraStyle(ECameraStyle Style);

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void SetTacticalZoomScale(float NewScale);

	void TriggerReviewSalvo();
	void LockNearestHostile();
	// Push the camera along a world direction. A spring brings it back.
	void AddCameraKick(const FVector& Direction, float Amount);
	void AddCameraShake(float Amount);
	float GetSalvoReadyFraction() const;

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void ResetFlightState(const FTransform& ResetTransform);

	void ApplyConfig();

	UFUNCTION(BlueprintCallable, Category = "Fleet")
	void ApplyShipByKey(FName ShipKey);

	UFUNCTION(BlueprintCallable, Category = "Fleet")
	void CycleShip(int32 Direction);

	void NotifyHitConfirmed(bool bKilled, bool bShield = false, bool bBreak = false);
    bool bShieldMarker = false;
    float BreakMarker = 0.f, LockAcquireTimer = 0.f, ReticleBloom = 0.f;

	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
	                         AController* EventInstigator, AActor* DamageCauser) override;

	float GetCurrentSpeedMs() const { return Velocity.Size() * 0.01f; }
	FVector GetVelocityVector() const { return Velocity; }
	bool HasTwinLaser() const { return FShipCatalog::GetAll()[CurrentShipIndex].Key == TEXT("twinboom"); }
	FString GetCurrentShipName() const { return CurrentShipName; }
	EShipFaction GetFaction() const { return CurrentFaction; }
	ECameraStyle GetCameraStyle() const { return CameraStyle; }
	bool IsInCutscene() const { return bCutsceneControl; }
	bool IsBoosting() const { return bBoosting; }
	bool IsFlipping() const { return FlipTime >= 0.f; }
	FVector2D GetAimCursorScreen() const { return AimCursorScreen; }
	bool HasMouseAim() const { return bHasMouseAim; }
	float GetHitMarkerTimer() const { return HitMarkerTimer; }
	float GetTimeSinceHit() const { return TimeSinceHit; }
	void DrainShield(float Amount); // An ion storm: no hit, but no recharge either.
	float GetKillMarkerTimer() const { return KillMarkerTimer; }
	float GetDamageFlashTimer() const { return DamageFlashTimer; }
	AAIShip* GetLockedTarget() const { return LockedTarget.Get(); }
	FVector ComputeLeadPoint(const AAIShip* Target) const;
	void EnsureValidTarget();

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	friend class AMissionOneDirector;
	struct FEngineAttachment
	{
		TObjectPtr<UPointLightComponent> Light;
		float BaseScale = 1.f;
		float LocalY = 0.f;
	};

	void ApplyCameraStyle();
	void RebuildSocketAttachments();
	void FirePrimary();
	void FireSalvo();
	void CycleTargetLock();
	float TargetScore(const AAIShip& Ship) const;
	void UpdateDriveAudio(float Dt);
	void UpdateExhaustVisuals(float Throttle, bool bBoostActive, float Strafe = 0.f);
	FVector GetAimDirection(FVector* OutConvergencePoint = nullptr) const;
	void StartFlip();
	void TickFlip(float Dt);
	void CancelFlip();
	void MirrorCursorAhead();
	float GetNosePitch() const;

	int32 CurrentShipIndex = 0;
	FString CurrentShipName = TEXT("Katuri Vesper");
	EShipFaction CurrentFaction = EShipFaction::Katuri;

	TArray<FName> WeaponSockets;
	TArray<FName> EngineSockets;
	TArray<FEngineAttachment> EngineAttachments;

	FVector Velocity = FVector::ZeroVector;
	FVector WorldAimPoint = FVector(10000.f, 0.f, 0.f);
	FVector2D AimCursorScreen = FVector2D::ZeroVector;
	bool bHasMouseAim = false;
	// The right stick moves a virtual cursor in chase view and points the nose in tactical view.
	bool ReadPadAim(const class APlayerController& PC, float Dt);
	FVector2D PadCursor = FVector2D(.5, .5);
	FVector PadHeading = FVector::ZeroVector;
	bool bPadOnTarget = false;
	float FlyLift = 0.f; // Climb (+) or dive (-) asked for by the chase cursor.
	TOptional<FVector2D> ReviewCursor; // 0-1 screen position, stands in for the mouse in checks.

	float ShipLengthCm = 1600.f;
	FVector HullHalfExtents = FVector(800.f, 650.f, 180.f);
	FVector LastDamageDirection = FVector::ZeroVector;
	int32 RadarZoomMode = 0;
	float VisualBankDeg = 0.f;
	float VisualPitchDeg = 0.f;
	float FlipTime = -1.f, FlipCooldownTimer = 0.f, FlipStartYaw = 0.f, FlipSide = 1.f;
	FVector FlipStartVelocity = FVector::ZeroVector;
    float VerticalVelocity = 0.f, LastStrafe = 0.f, StrafeTapTimer = 0.f, BoostKick = 0.f;
    float SalvoPrep = 0.f, CameraRollDeg = 0.f, HullFlash = 0.f;
    int32 LastLift = 0;
    bool bBoostEmpty = false;
    bool bBoostKeyWasDown = false;
    bool bBoostLatched = false; // With the boost key set to toggle.
    TWeakObjectPtr<AAIShip> LastLock;
	TArray<TWeakObjectPtr<AAIShip>> RecentLocks;
	float LockCycleTimer = 0.f;
	float FireTimer = 0.f;
	float SalvoTimer = 0.f;
	float CurrentThrottle = 0.3f;
	float CurrentStrafe = 0.f;
	float DriveGain = 0.045f;
	UPROPERTY()
	TObjectPtr<UAudioComponent> EngineAudio;
	UPROPERTY()
	TObjectPtr<UAudioComponent> BurnAudio;
	float TimeSinceHit = 10.f;
	float TimeSinceBoost = 10.f;
	float HitMarkerTimer = 0.f;
	float KillMarkerTimer = 0.f;
	float DamageFlashTimer = 0.f;
	float DamageSmokeTimer = 0.5f;
	float PickupBannerTimer = 0.f;
	FString PickupBannerText;
	FLinearColor PickupBannerColor = FLinearColor::White;
	float TacticalZoomScale = 1.0f;
	float CameraShakeStrength = 0.f;
	FVector CameraKick = FVector::ZeroVector, CameraKickSpeed = FVector::ZeroVector;
	int32 BurstShots = 0;
	float BurstIdle = 0.f;
	FVector BaseSocketOffset = FVector::ZeroVector;

	bool bCutsceneControl = false;
	bool bBoosting = false;
	bool bWasBoosting = false;

	TWeakObjectPtr<AAIShip> LockedTarget;
};
