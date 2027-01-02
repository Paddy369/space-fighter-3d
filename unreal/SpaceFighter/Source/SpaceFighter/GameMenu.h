#pragma once

#include "Containers/StaticArray.h"
#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "InputCoreTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameMenu.generated.h"

class APlayerController;
enum class ECameraStyle : uint8;

UENUM()
enum class EFlightAction : uint8
{
	Thrust = 0,
	Brake,
	TurnLeft,
	TurnRight,
	Climb,
	Dive,
	Boost,
	FirePrimary,
	FireSalvo,
	TargetLock,
	ToggleCamera,
	CycleWeaponNext,
	CycleWeaponPrev,
	MissionMenu,
	Flip,
	Count UMETA(Hidden)
};

enum class EPauseMenuTab : uint8
{
	Main = 0,
	Bindings,
	Options,
	Career
};

// Options page rows, in display order: ten per column.
enum class EMenuOption : uint8
{
	Difficulty,
	MasterVolume,
	MusicVolume,
	EffectsVolume,
	VoiceVolume,
	CameraMode,
	TacticalZoom,
	CameraShake,
	MouseAim,
	InvertElevation,
	DisplayMode,
	Resolution,
	RenderScale,
	FlashIntensity,
	VSync,
	ShowFps,
	BoostToggle,
	LargeText,
	SafeColors,
	Count
};

UCLASS()
class SPACEFIGHTER_API USpaceSettingsSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	TMap<FName, FKey> PrimaryBindings;

	UPROPERTY()
	TMap<FName, FKey> SecondaryBindings;

	UPROPERTY()
	float MasterVolume = 1.0f;

	UPROPERTY()
	float EffectsVolume = 1.0f;

	UPROPERTY()
	float VoiceVolume = 1.0f;

	UPROPERTY()
	float FlashIntensity = 1.0f;

	UPROPERTY()
	int32 RenderScale = 100;

	UPROPERTY()
	float CameraShakeScale = 1.0f;

	UPROPERTY()
	float TacticalZoomScale = 1.0f;

	UPROPERTY()
	bool bDefaultChaseCamera = false;

	UPROPERTY()
	bool bMouseAimEnabled = true;

	UPROPERTY()
	bool bInvertElevation = false;

	UPROPERTY()
	bool bShowFps = false;

	UPROPERTY()
	bool bBoostToggle = false;

	UPROPERTY()
	bool bLargeText = false;

	UPROPERTY()
	bool bSafeColors = false;

	UPROPERTY()
	int32 Difficulty = 0;

	UPROPERTY()
	int32 BindingSchemaVersion = 0;
};

namespace PauseMenuLayout
{
	// All coordinates are relative to the centre of the 1600 x 900 HUD safe area.
	inline constexpr int32 MainItemCount = 7;
	inline constexpr int32 BindingCount = static_cast<int32>(EFlightAction::Count);
	inline constexpr int32 OptionCount = static_cast<int32>(EMenuOption::Count);

	inline FBox2D MainButton(int32 Index)
	{
		const float Top = -200.f + Index * 63.f;
		return FBox2D({-560.f, Top}, {-110.f, Top + 54.f});
	}

	inline FBox2D BindingRow(int32 Index)
	{
		const int32 Col = Index / 8;
		const int32 Row = Index % 8;
		const float Left = Col == 0 ? -596.f : 16.f;
		const float Top = -212.f + Row * 56.f;
		return FBox2D({Left, Top}, {Left + 580.f, Top + 48.f});
	}

	inline FBox2D OptionRow(int32 Index)
	{
		const float Left = Index < 10 ? -596.f : 16.f;
		const float Top = -215.f + (Index % 10) * 47.f;
		return FBox2D({Left, Top}, {Left + 580.f, Top + 42.f});
	}

	inline FBox2D OptionPart(int32 Index, float Left, float Right)
	{
		const FBox2D Row = OptionRow(Index);
		return FBox2D({Row.Min.X + Left, Row.Min.Y + 5.f}, {Row.Min.X + Right, Row.Max.Y - 5.f});
	}

	inline FBox2D OptionMinus(int32 Index) { return OptionPart(Index, 302.f, 342.f); }
	inline FBox2D OptionValue(int32 Index) { return OptionPart(Index, 347.f, 527.f); }
	inline FBox2D OptionPlus(int32 Index) { return OptionPart(Index, 532.f, 572.f); }

	inline FBox2D MedalCell(int32 Index)
	{
		const FVector2D Corner(-150. + (Index % 5) * 150., -215. + (Index / 5) * 117.);
		return FBox2D(Corner, Corner + FVector2D(144., 111.));
	}

	inline const FBox2D HeaderBack({415.f, -335.f}, {600.f, -279.f});
	inline const FBox2D FooterReset({-596.f, 272.f}, {-350.f, 326.f});
	inline const FBox2D FooterReload({-330.f, 272.f}, {-70.f, 326.f});
	inline const FBox2D FooterBack({370.f, 272.f}, {596.f, 326.f});
}

UCLASS()
class SPACEFIGHTER_API USpaceMenuSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static USpaceMenuSubsystem* Get(const UWorld* World);
	static float GetMasterVolumeForWorld(const UWorld* World);
	static float GetEffectsVolumeForWorld(const UWorld* World); // Includes the master volume.

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override;

	void SuppressToggleThisFrame();
	void OpenPauseMenu(EPauseMenuTab Tab = EPauseMenuTab::Main);
	void ClosePauseMenu();

	bool IsActionDown(const APlayerController& PC, EFlightAction Action) const;
	bool WasActionPressed(const APlayerController& PC, EFlightAction Action) const;
	bool IsKeyBoundToAnyAction(const FKey& Key) const;
	FKey GetPrimaryKey(EFlightAction Action) const;
	FKey GetSecondaryKey(EFlightAction Action) const;
	FString GetKeyLabel(EFlightAction Action, bool bIncludeSecondary = false) const;
	static FName GetActionId(EFlightAction Action);
	static const TCHAR* GetActionTitle(EFlightAction Action);
	static FString FormatKeyShort(const FKey& Key);

	void RebindAction(EFlightAction Action, const FKey& NewKey);
	void ResetDefaultBindings();
	void ResetDefaultOptions();
	void CycleDifficulty(int32 Step);
	void SaveSettings();
	void LoadSettings();

	float GetMusicVolume() const { return MusicVolume; }
	float GetMasterVolume() const { return MasterVolume; }
	float GetEffectsVolume() const { return EffectsVolume; }
	float GetVoiceVolume() const { return VoiceVolume; }
	float GetFlashIntensity() const { return FlashIntensity; }
	float GetCameraShakeScale() const { return CameraShakeScale; }
	float GetTacticalZoomScale() const { return TacticalZoomScale; }
	void SetTacticalZoomScale(float NewScale, bool bPersist = true);
	bool IsMouseAimEnabled() const { return bMouseAimEnabled; }
	bool IsElevationInverted() const { return bInvertElevation; }
	bool IsFpsCounterEnabled() const { return bShowFps; }
	bool IsBoostToggled() const { return bBoostToggle; }
	bool UsesLargeText() const { return bLargeText; }
	bool UsesSafeColors() const { return bSafeColors; }
	void SetReadability(bool bLarge, bool bSafe) { bLargeText = bLarge; bSafeColors = bSafe; } // For captures.
	ECameraStyle GetPreferredCameraStyle() const;

	EPauseMenuTab GetActiveTab() const { return ActiveTab; }
	int32 GetSelectedIndex() const { return SelectedIndex; }
	int32 GetListeningAction() const { return ListeningAction; }
	FVector2D GetMenuCursor() const { return MenuCursor; }
	FString GetOptionValueText(int32 OptionIndex) const;
	FString GetConfigStatusBanner() const { return ConfigStatusBanner; }
	static const TCHAR* GetOptionTitle(int32 OptionIndex);
	static const TCHAR* GetOptionDescription(int32 OptionIndex);
	float GetSmoothedFps() const { return SmoothedFps; }

private:
	void InitDefaults();
	void ApplyLiveSettingsToPawn();
	void ApplyDisplaySettings();
	void CycleResolution(int32 Step);
	void PlayMenuCue(const TCHAR* Cue) const;
	void ExecuteMainButton(int32 Index, APlayerController& PC);
	void AdjustOption(int32 Index, int32 Delta);
	void UpdatePauseMenu(APlayerController& PC);
	bool PollRebindKey(APlayerController& PC, FKey& OutKey) const;

	TStaticArray<FKey, static_cast<int32>(EFlightAction::Count)> PrimaryKeys;
	TStaticArray<FKey, static_cast<int32>(EFlightAction::Count)> SecondaryKeys;

	float MasterVolume = 1.0f;
	float MusicVolume = .65f;
	float EffectsVolume = 1.0f;
	float VoiceVolume = 1.0f;
	float FlashIntensity = 1.0f;
	int32 RenderScale = 100;
	float CameraShakeScale = 1.0f;
	float TacticalZoomScale = 1.0f;
	bool bDefaultChaseCamera = false;
	bool bMouseAimEnabled = true;
	bool bInvertElevation = false;
	bool bShowFps = false;
	bool bBoostToggle = false;
	bool bLargeText = false;
	bool bSafeColors = false;

	bool bSelfReviewMode = false;
	EPauseMenuTab ActiveTab = EPauseMenuTab::Main;
	int32 SelectedIndex = 0;
	int32 ListeningAction = -1;
	FVector2D MenuCursor = FVector2D(-2000.0, -2000.0);
	uint64 SuppressedFrame = 0;
	float SmoothedFps = 60.f;
	FString ConfigStatusBanner;
};
