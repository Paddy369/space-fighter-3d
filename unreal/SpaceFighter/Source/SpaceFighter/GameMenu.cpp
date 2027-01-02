#include "GameMenu.h"

#include "Career.h"
#include "SafeSave.h"
#include "Gamepad.h"
#include "BattleAudio.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FighterPawn.h"
#include "GameConfig.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "MissionOneDirector.h"
#include "SpaceFighterGameMode.h"

namespace
{
	const FString SettingsSlotName = TEXT("SpaceFighterUserSettings");
	FString AudioSettingsPath()
	{
		return FConfigCacheIni::NormalizeConfigIniPath(FPaths::ProjectSavedDir() / TEXT("Config/SpaceFighterSettings.ini"));
	}

	constexpr int32 CurrentBindingSchemaVersion = 3;

	struct FActionMeta
	{
		const TCHAR* Id;
		const TCHAR* Title;
		FKey DefaultPrimary;
		FKey DefaultSecondary;
	};

	const FActionMeta& ActionMeta(EFlightAction Action)
	{
		static const FActionMeta Table[] = {
			{ TEXT("Thrust"),          TEXT("Thrust Forward"),     EKeys::W,                 EKeys::Up },
			{ TEXT("Brake"),           TEXT("Brake / Slow"),       EKeys::S,                 EKeys::Down },
			{ TEXT("TurnLeft"),        TEXT("Slide Left"),         EKeys::A,                 EKeys::Left },
			{ TEXT("TurnRight"),       TEXT("Slide Right"),        EKeys::D,                 EKeys::Right },
			{ TEXT("Climb"),           TEXT("Climb (Evade Up)"),   EKeys::E,                 EKeys::Invalid },
			{ TEXT("Dive"),            TEXT("Dive (Evade Down)"),  EKeys::Q,                 EKeys::Invalid },
			{ TEXT("Boost"),           TEXT("Afterburner"),        EKeys::LeftShift,         EKeys::RightShift },
			{ TEXT("FirePrimary"),     TEXT("Fire Primary"),       EKeys::LeftMouseButton,   EKeys::SpaceBar },
			{ TEXT("FireSalvo"),       TEXT("Twin Salvo"),         EKeys::RightMouseButton,  EKeys::Invalid },
			{ TEXT("TargetLock"),      TEXT("Cycle Target Lock"),  EKeys::Tab,               EKeys::T },
			{ TEXT("ToggleCamera"),    TEXT("Toggle Camera"),      EKeys::C,                 EKeys::Invalid },
			{ TEXT("CycleWeaponNext"), TEXT("Next Weapon"),        EKeys::F,                 EKeys::Invalid },
			{ TEXT("CycleWeaponPrev"), TEXT("Previous Weapon"),    EKeys::Z,                 EKeys::Invalid },
			{ TEXT("MissionMenu"),     TEXT("Mission Select"),     EKeys::M,                 EKeys::Invalid },
			{ TEXT("Flip"),            TEXT("180 Loop Reversal"),  EKeys::X,                 EKeys::Invalid },
		};
		static_assert(UE_ARRAY_COUNT(Table) == static_cast<int32>(EFlightAction::Count));
		const int32 Idx = FMath::Clamp(static_cast<int32>(Action), 0, static_cast<int32>(EFlightAction::Count) - 1);
		return Table[Idx];
	}

	const TArray<FKey>& BindableKeyPool()
	{
		static const TArray<FKey> Keys = {
			EKeys::A, EKeys::B, EKeys::C, EKeys::D, EKeys::E, EKeys::F, EKeys::G, EKeys::H, EKeys::I, EKeys::J,
			EKeys::K, EKeys::L, EKeys::M, EKeys::N, EKeys::O, EKeys::P, EKeys::Q, EKeys::R, EKeys::S, EKeys::T,
			EKeys::U, EKeys::V, EKeys::W, EKeys::X, EKeys::Y, EKeys::Z,
			EKeys::Zero, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five,
			EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine,
			EKeys::SpaceBar, EKeys::Tab, EKeys::LeftShift, EKeys::RightShift,
			EKeys::LeftControl, EKeys::RightControl, EKeys::LeftAlt, EKeys::RightAlt,
			EKeys::Up, EKeys::Down, EKeys::Left, EKeys::Right,
			EKeys::PageUp, EKeys::PageDown, EKeys::Home, EKeys::End, EKeys::Insert, EKeys::Delete,
			EKeys::BackSpace, EKeys::Comma, EKeys::Period, EKeys::Slash, EKeys::Semicolon,
			EKeys::LeftBracket, EKeys::RightBracket, EKeys::Hyphen, EKeys::Equals,
			EKeys::F5, EKeys::F6, EKeys::F7, EKeys::F8, EKeys::F9, EKeys::F10, EKeys::F11, EKeys::F12,
			EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::MiddleMouseButton,
			EKeys::ThumbMouseButton, EKeys::ThumbMouseButton2,
		};
		return Keys;
	}
}

USpaceMenuSubsystem* USpaceMenuSubsystem::Get(const UWorld* World)
{
	return World ? World->GetSubsystem<USpaceMenuSubsystem>() : nullptr;
}

float USpaceMenuSubsystem::GetMasterVolumeForWorld(const UWorld* World)
{
	if (const USpaceMenuSubsystem* Menu = Get(World))
	{
		return Menu->GetMasterVolume();
	}
	return 1.0f;
}

float USpaceMenuSubsystem::GetEffectsVolumeForWorld(const UWorld* World)
{
	const USpaceMenuSubsystem* Menu = Get(World);
	return Menu ? Menu->MasterVolume * Menu->EffectsVolume : 1.f;
}

void USpaceMenuSubsystem::PlayMenuCue(const TCHAR* Cue) const
{
	UBattleAudio::PlayLocal(GetWorld(), Cue, .30f);
}

TStatId USpaceMenuSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(USpaceMenuSubsystem, STATGROUP_Tickables);
}

void USpaceMenuSubsystem::InitDefaults()
{
	for (int32 I = 0; I < static_cast<int32>(EFlightAction::Count); ++I)
	{
		const FActionMeta& Meta = ActionMeta(static_cast<EFlightAction>(I));
		PrimaryKeys[I] = Meta.DefaultPrimary;
		SecondaryKeys[I] = Meta.DefaultSecondary;
	}
	MasterVolume = 1.0f;
	MusicVolume = .65f;
	EffectsVolume = VoiceVolume = FlashIntensity = 1.0f;
	RenderScale = 100;
	CameraShakeScale = 1.0f;
	TacticalZoomScale = 1.0f;
	bDefaultChaseCamera = false;
	bMouseAimEnabled = true;
	bInvertElevation = false;
	bShowFps = false;
	bBoostToggle = bLargeText = bSafeColors = false;
}

void USpaceMenuSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	bSelfReviewMode = FParse::Param(FCommandLine::Get(), TEXT("SelfReview"));
	InitDefaults();
	if (!bSelfReviewMode)
	{
		LoadSettings();
	}
	// -Difficulty=1..4 picks a level for automated runs.
	int32 Level = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("Difficulty="), Level))
	{
		FSpaceGameConfig::SelectDifficulty(static_cast<EGameDifficulty>(FMath::Clamp(Level, 1, static_cast<int32>(EGameDifficulty::Count)) - 1));
	}
}

void USpaceMenuSubsystem::CycleDifficulty(int32 Step)
{
	constexpr int32 Count = static_cast<int32>(EGameDifficulty::Count);
	const int32 Level = static_cast<int32>(FSpaceGameConfig::GetSelectedDifficulty());
	FSpaceGameConfig::SelectDifficulty(static_cast<EGameDifficulty>((Level + Step + Count) % Count));
	SaveSettings();
}

void USpaceMenuSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!bSelfReviewMode)
	{
		ApplyLiveSettingsToPawn();
		// Automation and -ResX keep the window they asked for.
		int32 Requested = 0;
		if (!GIsEditor && !FParse::Value(FCommandLine::Get(), TEXT("ResX="), Requested)) ApplyDisplaySettings();
	}
}

void USpaceMenuSubsystem::SuppressToggleThisFrame()
{
	SuppressedFrame = GFrameCounter;
}

void USpaceMenuSubsystem::OpenPauseMenu(EPauseMenuTab Tab)
{
	UWorld* World = GetWorld();
	if (!World) return;
	UGameplayStatics::SetGamePaused(World, true);
	ActiveTab = Tab;
	SelectedIndex = 0;
	ListeningAction = -1;
	SuppressToggleThisFrame();
}

void USpaceMenuSubsystem::ClosePauseMenu()
{
	UWorld* World = GetWorld();
	if (!World) return;
	ActiveTab = EPauseMenuTab::Main;
	SelectedIndex = 0;
	ListeningAction = -1;
	UGameplayStatics::SetGamePaused(World, false);
	SuppressToggleThisFrame();
}

FName USpaceMenuSubsystem::GetActionId(EFlightAction Action)
{
	return FName(ActionMeta(Action).Id);
}

const TCHAR* USpaceMenuSubsystem::GetActionTitle(EFlightAction Action)
{
	return ActionMeta(Action).Title;
}

FKey USpaceMenuSubsystem::GetPrimaryKey(EFlightAction Action) const
{
	const int32 Idx = static_cast<int32>(Action);
	return (Idx >= 0 && Idx < PrimaryKeys.Num()) ? PrimaryKeys[Idx] : EKeys::Invalid;
}

FKey USpaceMenuSubsystem::GetSecondaryKey(EFlightAction Action) const
{
	const int32 Idx = static_cast<int32>(Action);
	return (Idx >= 0 && Idx < SecondaryKeys.Num()) ? SecondaryKeys[Idx] : EKeys::Invalid;
}

FString USpaceMenuSubsystem::FormatKeyShort(const FKey& Key)
{
	if (!Key.IsValid()) return TEXT("—");
	if (Key == EKeys::LeftMouseButton) return TEXT("LMB");
	if (Key == EKeys::RightMouseButton) return TEXT("RMB");
	if (Key == EKeys::MiddleMouseButton) return TEXT("MMB");
	if (Key == EKeys::ThumbMouseButton) return TEXT("MB4");
	if (Key == EKeys::ThumbMouseButton2) return TEXT("MB5");
	if (Key == EKeys::SpaceBar) return TEXT("SPACE");
	if (Key == EKeys::LeftShift) return TEXT("L-SHIFT");
	if (Key == EKeys::RightShift) return TEXT("R-SHIFT");
	if (Key == EKeys::LeftControl) return TEXT("L-CTRL");
	if (Key == EKeys::RightControl) return TEXT("R-CTRL");
	if (Key == EKeys::LeftAlt) return TEXT("L-ALT");
	if (Key == EKeys::RightAlt) return TEXT("R-ALT");
	if (Key == EKeys::Tab) return TEXT("TAB");
	if (Key == EKeys::Up) return TEXT("UP");
	if (Key == EKeys::Down) return TEXT("DOWN");
	if (Key == EKeys::Left) return TEXT("LEFT");
	if (Key == EKeys::Right) return TEXT("RIGHT");
	if (Key == EKeys::LeftBracket) return TEXT("[");
	if (Key == EKeys::RightBracket) return TEXT("]");
	if (Key == EKeys::BackSpace) return TEXT("BKSP");
	return Key.GetDisplayName(false).ToString().ToUpper();
}

FString USpaceMenuSubsystem::GetKeyLabel(EFlightAction Action, bool bIncludeSecondary) const
{
	if (Gamepad::IsActive()) return Gamepad::Label(Action);
	const FString First = FormatKeyShort(GetPrimaryKey(Action));
	const FKey Sec = GetSecondaryKey(Action);
	if (bIncludeSecondary && Sec.IsValid())
	{
		return First + TEXT(" / ") + FormatKeyShort(Sec);
	}
	return First;
}

bool USpaceMenuSubsystem::IsActionDown(const APlayerController& PC, EFlightAction Action) const
{
	const FKey First = GetPrimaryKey(Action);
	const FKey Sec = GetSecondaryKey(Action);
	const FKey Pad = Gamepad::ForAction(Action);
	return (First.IsValid() && PC.IsInputKeyDown(First)) ||
	       (Sec.IsValid() && PC.IsInputKeyDown(Sec)) || (Pad.IsValid() && PC.IsInputKeyDown(Pad));
}

bool USpaceMenuSubsystem::WasActionPressed(const APlayerController& PC, EFlightAction Action) const
{
	const FKey First = GetPrimaryKey(Action);
	const FKey Sec = GetSecondaryKey(Action);
	const FKey Pad = Gamepad::ForAction(Action);
	return (First.IsValid() && PC.WasInputKeyJustPressed(First)) ||
	       (Sec.IsValid() && PC.WasInputKeyJustPressed(Sec)) || (Pad.IsValid() && PC.WasInputKeyJustPressed(Pad));
}

bool USpaceMenuSubsystem::IsKeyBoundToAnyAction(const FKey& Key) const
{
	if (!Key.IsValid()) return false;
	for (int32 I = 0; I < PrimaryKeys.Num(); ++I)
	{
		if (PrimaryKeys[I] == Key || SecondaryKeys[I] == Key) return true;
	}
	return false;
}

void USpaceMenuSubsystem::RebindAction(EFlightAction Action, const FKey& NewKey)
{
	const int32 Idx = static_cast<int32>(Action);
	if (!NewKey.IsValid() || Idx < 0 || Idx >= PrimaryKeys.Num()) return;

	const FKey OldKey = PrimaryKeys[Idx];
	if (OldKey == NewKey) return;

	// Avoid duplicate bindings: swap primary if another action owns NewKey, or clear colliding secondary.
	for (int32 I = 0; I < PrimaryKeys.Num(); ++I)
	{
		if (I == Idx) continue;
		if (PrimaryKeys[I] == NewKey)
		{
			PrimaryKeys[I] = OldKey;
		}
		if (SecondaryKeys[I] == NewKey)
		{
			SecondaryKeys[I] = EKeys::Invalid;
		}
	}
	if (SecondaryKeys[Idx] == NewKey)
	{
		SecondaryKeys[Idx] = EKeys::Invalid;
	}
	PrimaryKeys[Idx] = NewKey;
	SaveSettings();
}

void USpaceMenuSubsystem::ResetDefaultBindings()
{
	for (int32 I = 0; I < PrimaryKeys.Num(); ++I)
	{
		const FActionMeta& Meta = ActionMeta(static_cast<EFlightAction>(I));
		PrimaryKeys[I] = Meta.DefaultPrimary;
		SecondaryKeys[I] = Meta.DefaultSecondary;
	}
	SaveSettings();
}

void USpaceMenuSubsystem::ResetDefaultOptions()
{
	MasterVolume = 1.0f;
	MusicVolume = .65f;
	EffectsVolume = VoiceVolume = FlashIntensity = 1.0f;
	RenderScale = 100;
	CameraShakeScale = 1.0f;
	TacticalZoomScale = 1.0f;
	bDefaultChaseCamera = false;
	bMouseAimEnabled = true;
	bInvertElevation = false;
	bShowFps = false;
	bBoostToggle = bLargeText = bSafeColors = false;
	FSpaceGameConfig::SelectDifficulty(EGameDifficulty::Easy);
	if (GEngine)
	{
		if (UGameUserSettings* User = GEngine->GetGameUserSettings())
		{
			User->SetFullscreenMode(EWindowMode::WindowedFullscreen);
			User->SetVSyncEnabled(true);
		}
	}
	ApplyDisplaySettings();
	ApplyLiveSettingsToPawn();
	SaveSettings();
}

// Exclusive fullscreen is not offered: switching out of it can lose the D3D12
// swap chain. Borderless always renders at the desktop resolution.
void USpaceMenuSubsystem::ApplyDisplaySettings()
{
	UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!User) return;
	if (User->GetFullscreenMode() != EWindowMode::Windowed)
	{
		User->SetFullscreenMode(EWindowMode::WindowedFullscreen);
		const FIntPoint Desktop = User->GetDesktopResolution();
		if (Desktop.X > 0 && Desktop.Y > 0) User->SetScreenResolution(Desktop);
	}
	User->SetResolutionScaleValueEx(RenderScale);
	User->ApplySettings(false);
}

void USpaceMenuSubsystem::CycleResolution(int32 Step)
{
	UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!User || User->GetFullscreenMode() != EWindowMode::Windowed) return;
	static const FIntPoint Sizes[] = {{1280,720},{1600,900},{1920,1080},{2560,1440},{3200,1800},{3840,2160}};
	const FIntPoint Desktop = User->GetDesktopResolution();
	int32 Count = 1;
	while (Count < UE_ARRAY_COUNT(Sizes) && Sizes[Count].X <= Desktop.X && Sizes[Count].Y <= Desktop.Y) ++Count;
	int32 Current = 0;
	for (int32 I = 0; I < Count; ++I)
		if (Sizes[I].X <= User->GetScreenResolution().X) Current = I;
	User->SetScreenResolution(Sizes[(Current + Step + Count) % Count]);
	ApplyDisplaySettings();
}

void USpaceMenuSubsystem::SetTacticalZoomScale(float NewScale, bool bPersist)
{
	TacticalZoomScale = FMath::Clamp(NewScale, 0.65f, 2.20f);
	ApplyLiveSettingsToPawn();
	if (bPersist) SaveSettings();
}

ECameraStyle USpaceMenuSubsystem::GetPreferredCameraStyle() const
{
	return bDefaultChaseCamera ? ECameraStyle::ActionChase : ECameraStyle::Tactical25D;
}

void USpaceMenuSubsystem::ApplyLiveSettingsToPawn()
{
	UWorld* World = GetWorld();
	if (!World) return;
	if (APlayerController* PC = World->GetFirstPlayerController())
	{
		if (AFighterPawn* Pawn = Cast<AFighterPawn>(PC->GetPawn()))
		{
			Pawn->SetTacticalZoomScale(TacticalZoomScale);
		}
	}
}

void USpaceMenuSubsystem::SaveSettings()
{
	if (bSelfReviewMode) return;
	USpaceSettingsSave* Save = Cast<USpaceSettingsSave>(
		UGameplayStatics::CreateSaveGameObject(USpaceSettingsSave::StaticClass()));
	if (!Save) return;

	for (int32 I = 0; I < PrimaryKeys.Num(); ++I)
	{
		const FName Id = GetActionId(static_cast<EFlightAction>(I));
		Save->PrimaryBindings.Add(Id, PrimaryKeys[I]);
		Save->SecondaryBindings.Add(Id, SecondaryKeys[I]);
	}
	Save->MasterVolume = MasterVolume;
	Save->EffectsVolume = EffectsVolume;
	Save->VoiceVolume = VoiceVolume;
	Save->FlashIntensity = FlashIntensity;
	Save->RenderScale = RenderScale;
	const FString Ini = AudioSettingsPath();
	GConfig->SetFloat(TEXT("Audio"), TEXT("MusicVolume"), MusicVolume, Ini);
	GConfig->Flush(false, Ini);
	Save->CameraShakeScale = CameraShakeScale;
	Save->TacticalZoomScale = TacticalZoomScale;
	Save->bDefaultChaseCamera = bDefaultChaseCamera;
	Save->bMouseAimEnabled = bMouseAimEnabled;
	Save->bInvertElevation = bInvertElevation;
	Save->bShowFps = bShowFps;
	Save->bBoostToggle = bBoostToggle;
	Save->bLargeText = bLargeText;
	Save->bSafeColors = bSafeColors;
	Save->Difficulty = static_cast<int32>(FSpaceGameConfig::GetSelectedDifficulty());
	Save->BindingSchemaVersion = CurrentBindingSchemaVersion;

	SafeSave::Write(Save, SettingsSlotName);
}

void USpaceMenuSubsystem::LoadSettings()
{
	GConfig->GetFloat(TEXT("Audio"), TEXT("MusicVolume"), MusicVolume, AudioSettingsPath());
	MusicVolume = FMath::Clamp(MusicVolume, 0.f, 1.f);
	if (!SafeSave::Exists(SettingsSlotName)) return;
	const USpaceSettingsSave* Save = Cast<USpaceSettingsSave>(
		SafeSave::Read(SettingsSlotName));
	if (!Save) return;

	for (int32 I = 0; I < PrimaryKeys.Num(); ++I)
	{
		const FName Id = GetActionId(static_cast<EFlightAction>(I));
		if (const FKey* Key = Save->PrimaryBindings.Find(Id); Key && Key->IsValid())
		{
			PrimaryKeys[I] = *Key;
		}
		if (const FKey* Sec = Save->SecondaryBindings.Find(Id))
		{
			SecondaryKeys[I] = *Sec;
		}
	}
	// Migrate unmodified v1 saves so Tab cycles nearest hostile targets by default.
	if (Save->BindingSchemaVersion < CurrentBindingSchemaVersion)
	{
		const int32 TargetIdx = static_cast<int32>(EFlightAction::TargetLock);
		const int32 WeaponIdx = static_cast<int32>(EFlightAction::CycleWeaponNext);
		if (PrimaryKeys[TargetIdx] == EKeys::T && PrimaryKeys[WeaponIdx] == EKeys::Tab)
		{
			PrimaryKeys[TargetIdx] = EKeys::Tab;
			SecondaryKeys[TargetIdx] = EKeys::T;
			PrimaryKeys[WeaponIdx] = EKeys::X;
			SecondaryKeys[WeaponIdx] = EKeys::Invalid;
		}
	}
	// v3 moved climb/dive to E/Q, retired the strafe keys and gave X to the loop.
	// Only replace old defaults, and never take a key the pilot assigned elsewhere.
	if (Save->BindingSchemaVersion < 3)
	{
		auto Move = [this](EFlightAction Action, const FKey& From, const FKey& To)
		{
			const int32 Idx = static_cast<int32>(Action);
			if (PrimaryKeys[Idx] == From && !IsKeyBoundToAnyAction(To)) PrimaryKeys[Idx] = To;
		};
		// The loop has no saved key yet, so free its default before checking for clashes.
		const int32 FlipIdx = static_cast<int32>(EFlightAction::Flip);
		PrimaryKeys[FlipIdx] = EKeys::Invalid;
		Move(EFlightAction::Climb, EKeys::R, EKeys::E);
		Move(EFlightAction::Dive, EKeys::F, EKeys::Q);
		Move(EFlightAction::CycleWeaponNext, EKeys::X, EKeys::F);
		for (const FKey& Key : {EKeys::X, EKeys::V, EKeys::G, EKeys::B})
		{
			if (IsKeyBoundToAnyAction(Key)) continue;
			PrimaryKeys[FlipIdx] = Key;
			break;
		}
	}
	MasterVolume = FMath::Clamp(Save->MasterVolume, 0.0f, 1.0f);
	EffectsVolume = FMath::Clamp(Save->EffectsVolume, 0.0f, 1.0f);
	VoiceVolume = FMath::Clamp(Save->VoiceVolume, 0.0f, 1.0f);
	FlashIntensity = FMath::Clamp(Save->FlashIntensity, 0.25f, 1.0f);
	RenderScale = FMath::Clamp(Save->RenderScale, 50, 100);
	CameraShakeScale = FMath::Clamp(Save->CameraShakeScale, 0.0f, 1.0f);
	TacticalZoomScale = FMath::Clamp(Save->TacticalZoomScale, 0.65f, 2.20f);
	bDefaultChaseCamera = Save->bDefaultChaseCamera;
	bMouseAimEnabled = Save->bMouseAimEnabled;
	bInvertElevation = Save->bInvertElevation;
	bShowFps = Save->bShowFps;
	bBoostToggle = Save->bBoostToggle;
	bLargeText = Save->bLargeText;
	bSafeColors = Save->bSafeColors;
	FSpaceGameConfig::SelectDifficulty(static_cast<EGameDifficulty>(
		FMath::Clamp(Save->Difficulty, 0, static_cast<int32>(EGameDifficulty::Count) - 1)));
	if (Save->BindingSchemaVersion < CurrentBindingSchemaVersion)
	{
		SaveSettings();
	}
}

const TCHAR* USpaceMenuSubsystem::GetOptionTitle(int32 OptionIndex)
{
	static const TCHAR* Titles[] = {
		TEXT("DIFFICULTY"),
		TEXT("MASTER VOLUME"),
		TEXT("MUSIC VOLUME"),
		TEXT("EFFECTS VOLUME"),
		TEXT("VOICE VOLUME"),
		TEXT("CAMERA MODE"),
		TEXT("TACTICAL ZOOM"),
		TEXT("CAMERA SHAKE"),
		TEXT("MOUSE AIM STEERING"),
		TEXT("INVERT ELEVATION"),
		TEXT("DISPLAY MODE"),
		TEXT("RESOLUTION"),
		TEXT("RENDER SCALE"),
		TEXT("FLASH INTENSITY"),
		TEXT("VSYNC"),
		TEXT("FPS COUNTER"),
		TEXT("BOOST KEY"),
		TEXT("HUD TEXT"),
		TEXT("HUD COLORS"),
	};
	static_assert(UE_ARRAY_COUNT(Titles) == PauseMenuLayout::OptionCount);
	return Titles[FMath::Clamp(OptionIndex, 0, PauseMenuLayout::OptionCount - 1)];
}

const TCHAR* USpaceMenuSubsystem::GetOptionDescription(int32 OptionIndex)
{
	static const TCHAR* Descriptions[] = {
		TEXT("Changes apply when a mission starts or restarts."),
		TEXT("Scales every sound in the game."),
		TEXT("Adjust the adaptive score."),
		TEXT("Adjust weapons, explosions, engines and interface sounds."),
		TEXT("Adjust radio messages from both fleets."),
		TEXT("Overhead Tactical 2.5D or over-the-shoulder Action Chase."),
		TEXT("Distance of the tactical camera. The mouse wheel also changes it."),
		TEXT("Screen shake during hits, salvos and explosions."),
		TEXT("The mouse steers and aims, A / D slide. When off, A / D steer."),
		TEXT("Swaps the climb and dive directions."),
		TEXT("Borderless fills the desktop. Windowed uses the resolution below."),
		TEXT("Window size. Borderless always uses the desktop resolution."),
		TEXT("Resolution of the 3D scene. 100% is the sharpest."),
		TEXT("Lower this to soften explosion and impact flashes."),
		TEXT("Matches the display refresh rate to prevent tearing."),
		TEXT("Shows the frame rate in the top-right corner."),
		TEXT("Hold the key to boost, or press it once to start and again to stop."),
		TEXT("Large makes the small labels easier to read."),
		TEXT("Color-blind safe marks enemies orange and allies blue."),
	};
	static_assert(UE_ARRAY_COUNT(Descriptions) == PauseMenuLayout::OptionCount);
	return Descriptions[FMath::Clamp(OptionIndex, 0, PauseMenuLayout::OptionCount - 1)];
}

FString USpaceMenuSubsystem::GetOptionValueText(int32 OptionIndex) const
{
	switch (static_cast<EMenuOption>(OptionIndex))
	{
	case EMenuOption::Difficulty:
		return FSpaceGameConfig::DifficultyName(FSpaceGameConfig::GetSelectedDifficulty());
	case EMenuOption::MasterVolume:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(MasterVolume * 100.f));
	case EMenuOption::MusicVolume:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(MusicVolume * 100.f));
	case EMenuOption::EffectsVolume:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(EffectsVolume * 100.f));
	case EMenuOption::VoiceVolume:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(VoiceVolume * 100.f));
	case EMenuOption::RenderScale:
		return FString::Printf(TEXT("%d%%"), RenderScale);
	case EMenuOption::FlashIntensity:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(FlashIntensity * 100.f));
	case EMenuOption::Resolution:
		if (const UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr)
		{
			const FIntPoint Size = User->GetFullscreenMode() == EWindowMode::Windowed
				? User->GetScreenResolution() : User->GetDesktopResolution();
			return FString::Printf(TEXT("%d x %d"), Size.X, Size.Y);
		}
		return TEXT("—");
	case EMenuOption::CameraMode:
	{
		ECameraStyle Style = GetPreferredCameraStyle();
		if (const UWorld* World = GetWorld())
		{
			if (const APlayerController* PC = World->GetFirstPlayerController())
			{
				if (const AFighterPawn* Pawn = Cast<AFighterPawn>(PC->GetPawn()))
				{
					Style = Pawn->GetCameraStyle();
				}
			}
		}
		return Style == ECameraStyle::ActionChase ? TEXT("ACTION CHASE") : TEXT("TACTICAL 2.5D");
	}
	case EMenuOption::TacticalZoom:
		return FString::Printf(TEXT("%d%%"), FMath::RoundToInt(TacticalZoomScale * 100.f));
	case EMenuOption::CameraShake:
		return CameraShakeScale <= 0.01f ? TEXT("OFF") : FString::Printf(TEXT("%d%%"), FMath::RoundToInt(CameraShakeScale * 100.f));
	case EMenuOption::MouseAim:
		return bMouseAimEnabled ? TEXT("ON") : TEXT("OFF");
	case EMenuOption::InvertElevation:
		return bInvertElevation ? TEXT("INVERTED") : TEXT("STANDARD");
	case EMenuOption::DisplayMode:
		if (GEngine)
		{
			if (const UGameUserSettings* User = GEngine->GetGameUserSettings())
			{
				switch (User->GetFullscreenMode())
				{
				case EWindowMode::Windowed: return TEXT("WINDOWED");
				default: return TEXT("BORDERLESS");
				}
			}
		}
		return TEXT("BORDERLESS");
	case EMenuOption::VSync:
		if (GEngine)
		{
			if (const UGameUserSettings* User = GEngine->GetGameUserSettings())
			{
				return User->IsVSyncEnabled() ? TEXT("ON") : TEXT("OFF");
			}
		}
		return TEXT("ON");
	case EMenuOption::ShowFps:
		return bShowFps ? TEXT("ON") : TEXT("OFF");
	case EMenuOption::BoostToggle:
		return bBoostToggle ? TEXT("TOGGLE") : TEXT("HOLD");
	case EMenuOption::LargeText:
		return bLargeText ? TEXT("LARGE") : TEXT("STANDARD");
	case EMenuOption::SafeColors:
		return bSafeColors ? TEXT("COLOR-BLIND SAFE") : TEXT("STANDARD");
	default:
		return TEXT("—");
	}
}

void USpaceMenuSubsystem::AdjustOption(int32 Index, int32 Delta)
{
	const int32 Step = Delta >= 0 ? 1 : -1;
	switch (static_cast<EMenuOption>(Index))
	{
	case EMenuOption::Difficulty:
		CycleDifficulty(Step);
		return;
	case EMenuOption::MasterVolume:
		MasterVolume = FMath::Clamp(FMath::RoundToFloat((MasterVolume + Step * 0.10f) * 10.f) * 0.1f, 0.0f, 1.0f);
		break;
	case EMenuOption::MusicVolume:
		MusicVolume = FMath::Clamp(MusicVolume + Step * .05f, 0.f, 1.f);
		break;
	case EMenuOption::CameraMode:
	{
		ECameraStyle Current = GetPreferredCameraStyle();
		AFighterPawn* LivePawn = nullptr;
		if (UWorld* World = GetWorld())
		{
			if (APlayerController* PC = World->GetFirstPlayerController())
			{
				LivePawn = Cast<AFighterPawn>(PC->GetPawn());
				if (LivePawn) Current = LivePawn->GetCameraStyle();
			}
		}
		bDefaultChaseCamera = (Current != ECameraStyle::ActionChase);
		if (LivePawn)
		{
			LivePawn->SetCameraStyle(GetPreferredCameraStyle());
		}
		break;
	}
	case EMenuOption::TacticalZoom:
		TacticalZoomScale = FMath::Clamp(FMath::RoundToFloat((TacticalZoomScale + Step * 0.10f) * 20.f) * 0.05f, 0.65f, 2.20f);
		ApplyLiveSettingsToPawn();
		break;
	case EMenuOption::CameraShake:
		CameraShakeScale = FMath::Clamp(FMath::RoundToFloat((CameraShakeScale + Step * 0.25f) * 4.f) * 0.25f, 0.0f, 1.0f);
		break;
	case EMenuOption::MouseAim:
		bMouseAimEnabled = !bMouseAimEnabled;
		break;
	case EMenuOption::InvertElevation:
		bInvertElevation = !bInvertElevation;
		break;
	case EMenuOption::DisplayMode:
		if (UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr)
		{
			const bool bWindow = User->GetFullscreenMode() != EWindowMode::Windowed;
			User->SetFullscreenMode(bWindow ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen);
			if (bWindow) User->SetScreenResolution(FIntPoint(1600, 900));
			ApplyDisplaySettings();
		}
		break;
	case EMenuOption::Resolution:
		CycleResolution(Step);
		break;
	case EMenuOption::RenderScale:
	{
		static constexpr int32 Scales[] = {50, 67, 80, 100};
		int32 Current = 0;
		for (int32 I = 0; I < UE_ARRAY_COUNT(Scales); ++I) if (Scales[I] <= RenderScale) Current = I;
		RenderScale = Scales[FMath::Clamp(Current + Step, 0, UE_ARRAY_COUNT(Scales) - 1)];
		ApplyDisplaySettings();
		break;
	}
	case EMenuOption::EffectsVolume:
		EffectsVolume = FMath::Clamp(FMath::RoundToFloat((EffectsVolume + Step * .10f) * 10.f) * .1f, 0.f, 1.f);
		break;
	case EMenuOption::VoiceVolume:
		VoiceVolume = FMath::Clamp(FMath::RoundToFloat((VoiceVolume + Step * .10f) * 10.f) * .1f, 0.f, 1.f);
		break;
	case EMenuOption::FlashIntensity:
		FlashIntensity = FMath::Clamp(FlashIntensity + Step * .25f, .25f, 1.f);
		break;
	case EMenuOption::VSync:
		if (GEngine)
		{
			if (UGameUserSettings* User = GEngine->GetGameUserSettings())
			{
				User->SetVSyncEnabled(!User->IsVSyncEnabled());
				User->ApplySettings(false);
			}
		}
		break;
	case EMenuOption::ShowFps:
		bShowFps = !bShowFps;
		break;
	case EMenuOption::BoostToggle:
		bBoostToggle = !bBoostToggle;
		break;
	case EMenuOption::LargeText:
		bLargeText = !bLargeText;
		break;
	case EMenuOption::SafeColors:
		bSafeColors = !bSafeColors;
		break;
	default:
		return;
	}
	SaveSettings();
}

void USpaceMenuSubsystem::ExecuteMainButton(int32 Index, APlayerController& PC)
{
	UWorld* World = GetWorld();
	if (!World) return;

	AMissionOneDirector* Director = nullptr;
	if (TActorIterator<AMissionOneDirector> It(World); It) Director = *It;

	switch (Index)
	{
	case 0: // Resume
		ClosePauseMenu();
		break;
	case 1: // Restart Mission / Reset Arena
		ClosePauseMenu();
		if (Director)
		{
			Director->RestartMission();
		}
		else if (ASpaceFighterGameMode* GM = World->GetAuthGameMode<ASpaceFighterGameMode>())
		{
			GM->ResetArena();
		}
		break;
	case 2: // Select Mission (or Cycle Ship in FlightRange)
		if (Director)
		{
			Director->OpenMissionMenu();
			SuppressToggleThisFrame();
		}
		else if (AFighterPawn* Pawn = Cast<AFighterPawn>(PC.GetPawn()))
		{
			Pawn->CycleShip(1);
		}
		break;
	case 3: // Controls & Key Bindings
		ActiveTab = EPauseMenuTab::Bindings;
		SelectedIndex = 0;
		ListeningAction = -1;
		break;
	case 4: // Settings & Options
		ActiveTab = EPauseMenuTab::Options;
		SelectedIndex = 0;
		ListeningAction = -1;
		break;
	case 5: // Service record
		if (Director) ActiveTab = EPauseMenuTab::Career;
		SelectedIndex = Director ? 0 : Index;
		break;
	case 6: // Quit to Desktop
		UKismetSystemLibrary::QuitGame(World, &PC, EQuitPreference::Quit, false);
		break;
	default:
		break;
	}
}

bool USpaceMenuSubsystem::PollRebindKey(APlayerController& PC, FKey& OutKey) const
{
	for (const FKey& Key : BindableKeyPool())
	{
		if (PC.WasInputKeyJustPressed(Key))
		{
			OutKey = Key;
			return true;
		}
	}
	return false;
}

void USpaceMenuSubsystem::UpdatePauseMenu(APlayerController& PC)
{
	using namespace PauseMenuLayout;

	int32 Width = 0, Height = 0;
	PC.GetViewportSize(Width, Height);
	const float Scale = FMath::Min(Width / 1600.f, Height / 900.f);
	float MX = 0.f, MY = 0.f;
	MenuCursor = FVector2D(-2000.0, -2000.0);
	if (!Gamepad::IsActive() && Scale > 0.f && PC.GetMousePosition(MX, MY))
	{
		MenuCursor = FVector2D(MX - Width * 0.5f, MY - Height * 0.5f) / Scale;
	}

	auto Pressed = [&PC](const FKey& Key) { return Gamepad::Pressed(PC, Key); };

	// Listening for a new keybinding captures the very next input cleanly.
	if (ActiveTab == EPauseMenuTab::Bindings && ListeningAction >= 0)
	{
		if (Pressed(EKeys::Escape))
		{
			ListeningAction = -1;
			return;
		}
		FKey Captured;
		if (PollRebindKey(PC, Captured))
		{
			RebindAction(static_cast<EFlightAction>(ListeningAction), Captured);
			ListeningAction = -1;
		}
		return;
	}

	const bool bClick = Pressed(EKeys::LeftMouseButton);
	const bool bRightClick = Pressed(EKeys::RightMouseButton);
	const bool bEsc = Pressed(EKeys::Escape);

	if (ActiveTab == EPauseMenuTab::Main)
	{
		if (bEsc || Pressed(EKeys::P) || (bClick && HeaderBack.IsInside(MenuCursor)))
		{
			ClosePauseMenu();
			return;
		}
		if (Pressed(EKeys::Down) || Pressed(EKeys::S) || Pressed(EKeys::MouseScrollDown))
		{
			SelectedIndex = (SelectedIndex + 1) % MainItemCount;
		}
		if (Pressed(EKeys::Up) || Pressed(EKeys::W) || Pressed(EKeys::MouseScrollUp))
		{
			SelectedIndex = (SelectedIndex + MainItemCount - 1) % MainItemCount;
		}
		for (int32 I = 0; I < MainItemCount; ++I)
		{
			if (MainButton(I).IsInside(MenuCursor))
			{
				SelectedIndex = I;
				if (bClick)
				{
					ExecuteMainButton(I, PC);
					return;
				}
			}
		}
		if (Pressed(EKeys::Enter) || Pressed(EKeys::SpaceBar))
		{
			ExecuteMainButton(SelectedIndex, PC);
		}
		return;
	}

	if (ActiveTab == EPauseMenuTab::Bindings)
	{
		if (bEsc || bRightClick || (bClick && (HeaderBack.IsInside(MenuCursor) || FooterBack.IsInside(MenuCursor))))
		{
			ActiveTab = EPauseMenuTab::Main;
			SelectedIndex = 3;
			return;
		}
		if (bClick && FooterReset.IsInside(MenuCursor))
		{
			ResetDefaultBindings();
			return;
		}
		if (Pressed(EKeys::Down) || Pressed(EKeys::MouseScrollDown))
		{
			SelectedIndex = (SelectedIndex + 1) % BindingCount;
		}
		if (Pressed(EKeys::Up) || Pressed(EKeys::MouseScrollUp))
		{
			SelectedIndex = (SelectedIndex + BindingCount - 1) % BindingCount;
		}
		if (Pressed(EKeys::Right))
		{
			if (SelectedIndex < 8) SelectedIndex = FMath::Min(SelectedIndex + 8, BindingCount - 1);
		}
		if (Pressed(EKeys::Left))
		{
			if (SelectedIndex >= 8) SelectedIndex -= 8;
		}
		for (int32 I = 0; I < BindingCount; ++I)
		{
			if (BindingRow(I).IsInside(MenuCursor))
			{
				SelectedIndex = I;
				if (bClick)
				{
					ListeningAction = I;
					return;
				}
			}
		}
		if (Pressed(EKeys::Enter))
		{
			ListeningAction = SelectedIndex;
		}
		return;
	}

	if (ActiveTab == EPauseMenuTab::Career)
	{
		if (bEsc || bRightClick || (bClick && (HeaderBack.IsInside(MenuCursor) || FooterBack.IsInside(MenuCursor))))
		{
			ActiveTab = EPauseMenuTab::Main;
			SelectedIndex = 5;
			return;
		}
		const int32 Step = Pressed(EKeys::Right) ? 1 : Pressed(EKeys::Left) ? -1 :
			Pressed(EKeys::Down) ? Career::Columns : Pressed(EKeys::Up) ? -Career::Columns : 0;
		if (SelectedIndex + Step >= 0 && SelectedIndex + Step < Career::MedalCount) SelectedIndex += Step;
		for (int32 I = 0; I < Career::MedalCount; ++I)
			if (MedalCell(I).IsInside(MenuCursor)) SelectedIndex = I;
		return;
	}

	if (ActiveTab == EPauseMenuTab::Options)
	{
		if (bEsc || bRightClick || (bClick && (HeaderBack.IsInside(MenuCursor) || FooterBack.IsInside(MenuCursor))))
		{
			ActiveTab = EPauseMenuTab::Main;
			SelectedIndex = 4;
			return;
		}
		if (bClick && FooterReset.IsInside(MenuCursor))
		{
			ResetDefaultOptions();
			return;
		}
		if (bClick && FooterReload.IsInside(MenuCursor))
		{
			FSpaceGameConfig::Reload();
			if (UWorld* World = GetWorld())
			{
				if (APlayerController* FirstPC = World->GetFirstPlayerController())
				{
					if (AFighterPawn* Pawn = Cast<AFighterPawn>(FirstPC->GetPawn()))
					{
						Pawn->ApplyConfig();
					}
				}
			}
			const int32 Files = FSpaceGameConfig::GetLoadedConfigPaths().Num();
			ConfigStatusBanner = FString::Printf(TEXT("RELOADED %d CONFIG FILE%s"), Files, Files == 1 ? TEXT("") : TEXT("S"));
			return;
		}
		if (Pressed(EKeys::Down) || Pressed(EKeys::MouseScrollDown))
		{
			SelectedIndex = (SelectedIndex + 1) % OptionCount;
		}
		if (Pressed(EKeys::Up) || Pressed(EKeys::MouseScrollUp))
		{
			SelectedIndex = (SelectedIndex + OptionCount - 1) % OptionCount;
		}
		if (Pressed(EKeys::Left) || Pressed(EKeys::A))
		{
			AdjustOption(SelectedIndex, -1);
		}
		if (Pressed(EKeys::Right) || Pressed(EKeys::D) || Pressed(EKeys::Enter) || Pressed(EKeys::SpaceBar))
		{
			AdjustOption(SelectedIndex, 1);
		}
		for (int32 I = 0; I < OptionCount; ++I)
		{
			if (OptionRow(I).IsInside(MenuCursor))
			{
				SelectedIndex = I;
				if (bClick)
				{
					if (OptionMinus(I).IsInside(MenuCursor))
					{
						AdjustOption(I, -1);
					}
					else
					{
						AdjustOption(I, 1);
					}
					return;
				}
			}
		}
	}
}

void USpaceMenuSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (DeltaTime > 0.0001f)
	{
		SmoothedFps = FMath::Lerp(SmoothedFps, 1.f / DeltaTime, 0.1f);
	}
	UWorld* World = GetWorld();
	if (!World) return;
	APlayerController* PC = World->GetFirstPlayerController();
	if (!PC) return;
	Gamepad::Track(*PC);
	if (bSelfReviewMode) return;

	AMissionOneDirector* Director = nullptr;
	if (TActorIterator<AMissionOneDirector> It(World); It) Director = *It;
	if (Director && Director->GetMissionSelection() != 0)
	{
		return;
	}
	if (SuppressedFrame == GFrameCounter)
	{
		return;
	}

	const bool bPaused = UGameplayStatics::IsGamePaused(World);
	if (!bPaused)
	{
		const bool bCutscene = Director && Director->IsCutsceneActive();
		if (PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right) ||
		    (!bCutscene && PC->WasInputKeyJustPressed(EKeys::P)))
		{
			OpenPauseMenu(EPauseMenuTab::Main);
			PlayMenuCue(TEXT("UIConfirm"));
		}
		return;
	}

	// One place for menu sounds: compare the page before and after the input.
	const EPauseMenuTab OldTab = ActiveTab;
	const int32 OldRow = SelectedIndex, OldListening = ListeningAction;
	const FString OldValue = ActiveTab == EPauseMenuTab::Options ? GetOptionValueText(SelectedIndex) : FString();
	UpdatePauseMenu(*PC);
	if (!UGameplayStatics::IsGamePaused(World) || (ActiveTab != OldTab && ActiveTab == EPauseMenuTab::Main)) PlayMenuCue(TEXT("UIBack"));
	else if (ActiveTab != OldTab || ListeningAction != OldListening) PlayMenuCue(TEXT("UIConfirm"));
	else if (SelectedIndex != OldRow) PlayMenuCue(TEXT("UIMove"));
	else if (ActiveTab == EPauseMenuTab::Options && GetOptionValueText(SelectedIndex) != OldValue) PlayMenuCue(TEXT("UITick"));
}
