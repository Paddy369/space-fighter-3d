#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "FighterPawn.generated.h"

class UCameraComponent;
class UPointLightComponent;
class USpringArmComponent;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EFlightMode : uint8
{
	Overhead2D UMETA(DisplayName = "Overhead 2.5D"),
	Chase3D UMETA(DisplayName = "Free 3D Chase")
};

UCLASS()
class SPACEFIGHTER_API AFighterPawn : public APawn
{
	GENERATED_BODY()

public:
	AFighterPawn();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HullMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	EFlightMode FlightMode = EFlightMode::Overhead2D;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float ThrustAcceleration = 5600.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float BrakeDeceleration = 6.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float PassiveDrag = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float MaxSpeed = 6500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float YawRateDeg = 125.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float PitchRateDeg = 95.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Flight")
	float RollRateDeg = 140.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float FireCooldown = 0.18f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat")
	float ProjectileSpeed = 28000.f;

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void ToggleFlightMode();

	UFUNCTION(BlueprintCallable, Category = "Flight")
	void ResetFlightState(const FTransform& ResetTransform);

	UFUNCTION(BlueprintCallable, Category = "Fleet")
	void CycleShip(int32 Direction);

	float GetCurrentSpeedMs() const { return Velocity.Size() * 0.01f; }
	FString GetCurrentShipName() const;
	EFlightMode GetFlightMode() const { return FlightMode; }
	int32 GetWeaponSocketCount() const { return WeaponSockets.Num(); }
	int32 GetEngineSocketCount() const { return EngineSockets.Num(); }

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FEngineAttachment
	{
		FName SocketName;
		TObjectPtr<UStaticMeshComponent> Plume;
		TObjectPtr<UPointLightComponent> Light;
		float BaseScale = 1.f;
	};

	void ApplyFlightModeCamera();
	void RebuildSocketAttachments();
	void FireWeapons();
	void UpdateExhaustVisuals(float Throttle);
	void InitializeFleetRoster();

	TArray<FString> FleetPaths;
	int32 CurrentShipIndex = 0;
	TArray<FName> WeaponSockets;
	TArray<FName> EngineSockets;
	TArray<FEngineAttachment> EngineAttachments;

	FVector Velocity = FVector::ZeroVector;
	float InitialZ = 0.f;
	float ShipLengthCm = 1400.f;
	float FireTimer = 0.f;
	float VisualBank = 0.f;
	float CurrentThrottle = 0.f;
};
