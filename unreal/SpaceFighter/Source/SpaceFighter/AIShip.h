#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShipCatalog.h"
#include "AIShip.generated.h"

class UStaticMeshComponent;
class ASolidRock;
enum class ETwinboomState : uint8 { Positioning, Charging, Sweeping, PeelOffCool };
enum class ECarrierOrder : uint8 { Free, EscortCarrier, StrikeWing };

UENUM(BlueprintType)
enum class EAIBehavior : uint8
{
	Patrol,
	HoldBase,
	EscortToJump,
	TransportRun,
	StationaryOutpost,
	Combat,
	Rammer,
	Retreat,
	RegroupAtOutpost
};

enum class EShipPart : uint8 { Gun, Drive, Bay };

// One breakable part of a large hull. Local is in mesh space and Health runs from 1 to 0.
struct FShipPart
{
    EShipPart Kind;
    TArray<FName, TInlineAllocator<4>> Sockets;
    FVector Local;
    float Health = 1.f;
};

enum class EElite : uint8 { None, Warden, Duelist }; // See Elites.cpp.

UCLASS()
class SPACEFIGHTER_API AAIShip : public AActor
{
	GENERATED_BODY()

public:
	AAIShip();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	FName ShipKey = NAME_None;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	FString DisplayName;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Ship")
	EShipFaction Faction = EShipFaction::Terran;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	EAIBehavior Behavior = EAIBehavior::Combat;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	FVector HomeLocation = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	FVector JumpPointLocation = FVector(46000.f, 22000.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	float PatrolRadius = 5500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	float DefenseRadius = 21000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsAlliedObjective = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsTransport = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsCarrier = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsCarrierCraft = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bIsBossOutpost = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bCutsceneShip = false;

	bool bArriving = false;
	bool bAce = false;       // Lieutenant Rook: hunts the pilot alone.
	bool bAceFlees = false;  // Breaks off when beaten instead of dying.
	void DrainShield(float Amount) { CurrentShield = FMath::Max(0.f, CurrentShield - Amount); TimeSinceHit = FMath::Min(TimeSinceHit, 1.f); }
	void MakeAce(float Hull, float Shield, bool bFlees);
	EElite Elite = EElite::None;
	bool bEliteAsked = false;
	float ShelterTime = 0.f; // Covered by a Warden while positive.
	TWeakObjectPtr<AAIShip> Shelter;
	void MakeElite(EElite Kind);
	const TCHAR* EliteName() const;
	bool bClearToJump = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	bool bEscaped = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float IncomingDamageMultiplier = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxShield = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float MaxHull = 80.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentShield = 80.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	float CurrentHull = 80.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "AI")
	TArray<FVector> PatrolWaypoints;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bLastHitByPlayer = false;

	float LastPlayerHitTime = -100.f;
	float PlayerDamageDealt = 0.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat")
	bool bDestroyed = false;

	UFUNCTION(BlueprintCallable, Category = "Ship")
	void ConfigureShip(FName InShipKey, EShipFaction InFaction, const FString& Callsign = TEXT(""));

	void TriggerWarpOut();
	const TArray<FShipPart>& GetParts() const { return Parts; }
	FVector PartLocation(const FShipPart& Part) const;
	float PartsLeft(EShipPart Kind) const; // 1 when the hull never had any.
    int32 SquadId = 0;
    float FlankAngle = 0.f;
    TWeakObjectPtr<AAIShip> SquadLeader;
    float PhasePulse = 0.f;
    int32 StationPhase = 0;
	void ForceExplode(bool bSplashEnemies = false);
	FVector GetVelocityVector() const { return Velocity; }
	const AActor* GetCombatTarget() const { return CachedTarget.Get(); }
	FVector GetHullHalfExtents() const { return HullHalfExtents; }
	void MakeCarrierCraft();
	// Scripted durability. Hostile ships still scale with the difficulty.
	void SetDurability(float Hull, float Shield);
	double BounceOff(const FVector& Out, double Depth); // Leaves a rock and returns the impact speed.
	float GetShipLengthCm() const { return ShipLengthCm; }
	bool HasTwinBeams() const { return Spec.Role == EAITacticalRole::LaserKiter; }
	bool IsStationary() const { return Behavior == EAIBehavior::StationaryOutpost; }
	bool WasCreditedToPlayer(float WorldTime) const;

	virtual float TakeDamage(float DamageAmount, const FDamageEvent& DamageEvent,
	                         AController* EventInstigator, AActor* DamageCauser) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaTime) override;

private:
	friend class UFleetCommandSubsystem;
	friend class AMissionOneDirector;
	void AttachExhaust();
    void BuildParts();
    void DamagePart(const FVector& Where, float Damage, bool bPilot);
    void BreakPart(FShipPart& Part, bool bPilot);
    void TickParts(float Dt);
    TArray<FShipPart> Parts;
    int32 Scars = 0;
    float PartFlameTimer = 0.f;
	AActor* AcquireTarget();
	float NextFireDelay(float Low, float High) const;
	void FireAt(AActor* Target);

	void TickHangar(float Dt);
    FVector BayLocation(int32 Index) const;
    void TickWreck(float Dt);
    void CheckStationPhase();
    // Closest this ship lets its centre come to a hostile one.
    float HoldDistance(const AActor* Other) const;
    bool KeepsStandoff() const;
    void HoldStandoff(const AActor* Other, FVector& Course) const;
    void AvoidRocks(FVector& Heading, float Speed, float Dt); // These four are in SolidRocks.cpp.
    void HoldOffRocks();
    double RockGirth() const;
    bool ClearsRock(const ASolidRock& Rock) const;
    float AvoidSide = 1.f, AvoidTime = 0.f;
    static float RingBearing(float Dist, float Ring);
    FVector LeadPursuit(const AActor* Target, float Seconds) const;
    float BreakTime = 0.f;
    // Orders from UFleetCommandSubsystem. Cleared when a ship leaves its wing.
    TWeakObjectPtr<AActor> WingTarget;
    FVector WingPoint = FVector::ZeroVector;
    bool bWingForming = false;
    bool bWingOrdered = false;  // The pilot chose the target.
    bool bWingRecalled = false; // Fly with the pilot. WingPoint is then relative to the pilot's heading.
    float WingPace = 1.f;
    float FallBackTimer = 0.f, FallBackCooldown = 0.f;
    float PushTimer = 0.f, PushCooldown = 0.f;
    void SteerCombat(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe);
    void PushAttack(const FVector& To, float Dist, float Hold, float Dt, FVector& Heading, float& Speed);
    void SteerAce(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe);
    float AceClock = 0.f, AceRoll = 0.f;
    int32 AceBurst = 0;
    void SteerTwin(AActor* Target, float Dt, FVector& Heading, float& Speed, float& Strafe);
    AAIShip* ScreenAnchor() const;
    FShipSpec Spec;
    TWeakObjectPtr<AAIShip> ParentCarrier;
    TWeakObjectPtr<AActor> SquadFocusTarget;
    TWeakObjectPtr<AAIShip> BurstLeader;
    ECarrierOrder Order = ECarrierOrder::Free;
    ETwinboomState TwinState = ETwinboomState::Positioning;
    float TurnRate = 0.f, StateTime = 0.f, LockedZ = 0.f, PeelZ = 0.f;
    float HitFlash = 0.f, GlowPulse = 0.f, BayPrepTimer = 0.f, LaunchClearTimer = 0.f;
    float EvasionTimer = 0.f, EvadeZ = 0.f, AttackTime = 0.f;
    bool bBreakaway = false, bSecondShot = false, bSprint = false;
    TOptional<float> TacticalHeight;
    int32 BurstLeft = 0, BurstSize = 0, EmergencyCraft = 0;
    float DyingTime = 0.f, DyingDuration = 0.f;
    // A large hull snaps in two. Each half burns away on its own course.
    void BreakHull();
    UPROPERTY()
    TObjectPtr<class UStaticMeshComponent> WreckHalves[2];
    UPROPERTY()
    TObjectPtr<class UMaterialInstanceDynamic> WreckSkins[2];
    float SnapTime = 0.f;
    TArray<FName> DamageSockets;
	TArray<FName> WeaponSockets;
	TArray<FName> BaySockets;
	TArray<TWeakObjectPtr<AAIShip>> LaunchedWing;
	TWeakObjectPtr<AActor> CachedTarget;
	float RetargetTimer = 0.f;

	FVector Velocity = FVector::ZeroVector;
	FVector HullHalfExtents = FVector(700.f, 500.f, 180.f);
	float FormationPhase = 0.f;
	float FormationTime = 0.f;
	float ShipLengthCm = 1400.f;
	float VisualBankDeg = 0.f;
	float FireCooldown = 0.4f;
	float RetreatTimer = 0.f;
	float PatrolAngle = 0.f;
	float OrbitDir = 1.f;
	float TimeSinceHit = 10.f;
	float CarrierLaunchTimer = 7.f;
	int32 CarrierLaunchRemaining = 6;
	int32 NextWeaponIndex = 0;
	int32 NextBayIndex = 0;
	int32 CurrentWaypointIndex = 0;
	float DamageSmokeTimer = 0.5f;
	float ContactDamageCooldown = 0.f;
	bool bWarpingOut = false;
};
