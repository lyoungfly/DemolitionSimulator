#include "DemolitionPlayerController.h"
#include "DemolitionGameMode.h"
#include "DemolitionAudioSubsystem.h"
#include "Camera/PlayerCameraManager.h"
#include "InputActionValue.h"
#include "DemolitionCharacter.h"
#include "DemolitionExcavatorPawn.h"
#include "DemolitionEconomy.h"
#include "DestructibleAssetActor.h"
#include "SDemolitionOverlay.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputMappingContext.h"
#include "InputAction.h"
#include "HAL/IConsoleManager.h"

namespace
{
    void ApplyVisualQuality(uint8 Preset)
    {
        const bool Legacy = FParse::Param(FCommandLine::Get(),TEXT("d3d11"));
        const bool Fast = Preset==2 || Legacy;
        auto Set=[](const TCHAR* Name,float Value)
        {
            if (auto* Var=IConsoleManager::Get().FindConsoleVariable(Name))
                Var->Set(Value,ECVF_SetByConsole);
        };
        Set(TEXT("r.ScreenPercentage"),Preset==2 ? 70 : Preset==1 ? 85 : 100);
        Set(TEXT("r.AntiAliasingMethod"),Legacy ? 2 : 4);
        Set(TEXT("r.DynamicGlobalIlluminationMethod"),Fast ? 0 : 1);
        Set(TEXT("r.ReflectionMethod"),Fast ? 2 : 1);
        Set(TEXT("r.Lumen.TranslucencyReflections.FrontLayer.Enable"),!Fast && !Preset);
        Set(TEXT("r.Shadow.Virtual.Enable"),!Fast);
        Set(TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"),Preset ? -.5f : -1.5f);
        Set(TEXT("r.VolumetricFog"),!Fast);
        Set(TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"),Preset ? 32 : 16);
        Set(TEXT("r.Lumen.Reflections.DownsampleFactor"),Preset ? 2 : 1);
        UE_LOG(LogTemp,Display,TEXT("DSB_QUALITY preset=%d legacy=%d"),Preset,Legacy);
    }
}

void ADemolitionPlayerController::BeginPlay()
{
    Super::BeginPlay();
    if (!IsLocalController()) return;
    Save = GetGameInstance()->GetSubsystem<UDemolitionSaveSubsystem>();
    Site = GetWorld()->GetSubsystem<UDemolitionWorldSubsystem>();
    auto* PS = GetPlayerState<ADemolitionPlayerState>();
    if (!Save || !Save->State || !PS || !Site) return;
    Bank = PS->Economy;
    Bank->Account = Save->State;
    ApplyVisualQuality(Save->State->VisualQuality);
    Site->Bind(Bank);
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
        if (It->ActorHasTag(TEXT("DS_ElevatedDeck"))) { HighDeck = *It; break; }
    Worker = Cast<ADemolitionCharacter>(GetPawn());
    if (Worker)
    {
        SafeWorker = Worker->GetActorLocation();
        UpdateDecks();
        if (Save->bPreview || Save->State->SpawnPad != 0) TravelToPad(Save->State->SpawnPad);
    }
    if (auto* View = GetWorld()->GetGameViewport(); View && !FParse::Param(FCommandLine::Get(),TEXT("DemolitionLoadShots")))
    {
        SAssignNew(Overlay,SDemolitionOverlay).Owner(this);
        Overlay->SetVisibility(EVisibility::HitTestInvisible);
        View->AddViewportWidgetContent(Overlay.ToSharedRef(),100);
    }
    CaptureGameMouse();
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Start(Save->State);
    InstallInput();
    if (!Save->Status.IsEmpty()) Site->Message(Save->Status,4);
    SavedSequence = Save->State->CommitSeq;
    UE_LOG(LogTemp,Display,TEXT("DS_CONTROLLER worker=%d overlay=%d input=%d"),Worker!=nullptr,Overlay.IsValid(),Context!=nullptr);
}

void ADemolitionPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Overlay.IsValid())
    {
        if (auto* View = GetWorld()->GetGameViewport()) View->RemoveViewportWidgetContent(Overlay.ToSharedRef());
        Overlay.Reset();
    }
    if (auto* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
        if (Context) Input->RemoveMappingContext(Context);
    Super::EndPlay(Reason);
}

void ADemolitionPlayerController::SetupInputComponent()
{
    Super::SetupInputComponent();
    InstallInput();
}

void ADemolitionPlayerController::InstallInput()
{
    auto* Inputs = Cast<UEnhancedInputComponent>(InputComponent);
    auto* Local = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
    if (Context || !Inputs || !Local) return;
    Context = NewObject<UInputMappingContext>(this);
    const TArray<FKey> Keys = {EKeys::B,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,
        EKeys::E,EKeys::R,EKeys::RightMouseButton,EKeys::SpaceBar,EKeys::LeftMouseButton,
        EKeys::F5,EKeys::F9,EKeys::Tab,EKeys::MouseScrollUp,EKeys::MouseScrollDown,EKeys::Escape,EKeys::G,EKeys::V,EKeys::C};
    for (int32 I = 0; I < Keys.Num(); ++I)
    {
        auto* Action = NewObject<UInputAction>(Context);
        Context->MapKey(Action,Keys[I]);
        Inputs->BindAction(Action,ETriggerEvent::Started,this,&ThisClass::OnKey,I);
        if (I == 7) Inputs->BindAction(Action,ETriggerEvent::Completed,this,&ThisClass::ReleaseCharge);
    }
    auto* LookAction = NewObject<UInputAction>(Context,TEXT("IA_Look"));
    LookAction->ValueType = EInputActionValueType::Axis2D;
    Context->MapKey(LookAction,EKeys::Mouse2D);
    Inputs->BindAction(LookAction,ETriggerEvent::Triggered,this,&ThisClass::Look);
    Local->AddMappingContext(Context,1);
}

FVector2D ADemolitionPlayerController::LookDegrees(FVector2D Delta,float Sensitivity,bool Invert)
{
    // 800 counts/inch, 17.5 cm per full turn. Mouse deltas are already per frame.
    constexpr double DegreesPerCount=360.*2.54/(800.*17.5);
    Delta *= DegreesPerCount*FMath::Clamp(Sensitivity,.2f,3.f);
    if (Invert) Delta.Y = -Delta.Y;
    return Delta;
}

void ADemolitionPlayerController::Look(const FInputActionValue& Value)
{
    if (bMenu || bTravel || !Save || !Save->State) return;
    const auto D = LookDegrees(Value.Get<FVector2D>(),Save->State->MouseSensitivity,Save->State->bInvertY);
    AddYawInput(D.X);
    AddPitchInput(D.Y);
}

void ADemolitionPlayerController::CaptureGameMouse()
{
    bShowMouseCursor = false;
    SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
    if (auto* Viewport = GetWorld()->GetGameViewport())
    {
        Viewport->SetMouseCaptureMode(EMouseCaptureMode::CapturePermanently_IncludingInitialMouseDown);
        Viewport->SetMouseLockMode(EMouseLockMode::LockOnCapture);
    }
}

void ADemolitionPlayerController::AdjustSetting(int32 Id,float Value)
{
    if (!Save || !Save->State || !bMenu) return;
    auto& S = *Save->State;
    Value=FMath::Clamp(Value,0.f,1.f);
    switch (Id)
    {
        case 50: S.MouseSensitivity=FMath::Clamp(FMath::RoundToFloat((.2f+2.8f*Value)*100)*.01f,.2f,3.f); break;
        case 51: S.bInvertY=!S.bInvertY; break;
        case 52: S.MasterVolume=Value; break;
        case 53: S.DestructionVolume=Value; break;
        case 54: S.VehicleVolume=Value; break;
        case 55: case 56: case 57:
            S.VisualQuality=uint8(Id-55);
            ApplyVisualQuality(S.VisualQuality);
            break;
        default: return;
    }
    ++S.CommitSeq;
    bSettingsDirty=true;
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->ApplyMix();
}

bool ADemolitionPlayerController::Driving() const { return IsValid(Machine) && GetPawn() == Machine; }

void ADemolitionPlayerController::OnKey(int32 Code)
{
    if (!Bank || bTravel) return;
    if (Code == 0 || Code == 12 || Code == 15) { ToggleMenu(); return; }
    if (Code == 10 || Code == 11) { MenuAction(Code); return; }
    if (Code == 16 && !Save->bPreview) { MenuAction(40); return; }
    if (bMenu || !Worker) return;
    if (Code == 18 && Driving()) { Machine->ToggleManual(); return; }
    if ((Code == 13 || Code == 14) && Driving()) { Machine->Zoom(Code==13 ? -160.f : 160.f); return; }
    if (Code == 17 && Driving()) { Machine->ToggleWideView(); return; }
    if (Code >= 1 && Code <= 4) Choose(Code);
    else if (Code == 5 && LastSeatFrame!=GFrameCounter)
    {
        LastSeatFrame=GFrameCounter;
        if (Driving()) bLeavingCab=true;
        else PossessionSwitch();
    }
    else if (Code == 6)
    {
        if (Driving()) Summon();
        else TravelToPad(Save->State->SpawnPad);
    }
    else if (Code == 7)
    {
        if (Driving()) Machine->Strike(true);
        else Worker->Charge(true);
    }
    else if (Code == 8)
    {
        if (Driving()) Machine->Tracks->Brake();
        else Worker->BufferJump();
    }
    else if (Code == 9)
    {
        if (Driving()) Machine->Strike(false);
        else Worker->Strike(false);
    }
    else if ((Code == 13 || Code == 14) && !Driving())
    {
        for (int32 Step = 1; Step <= 3; ++Step)
        {
            const int32 Next = (Worker->CurrentTier-1+(Code == 13 ? Step : -Step)+3)%3+1;
            if (Save->State->Owns(Next)) { Choose(Next); break; }
        }
    }
}

void ADemolitionPlayerController::ReleaseCharge()
{
    if (!bMenu && Worker && !Driving()) Worker->Charge(false);
}

void ADemolitionPlayerController::PlayerTick(float Dt)
{
    Super::PlayerTick(Dt);
    if (!Bank || bTravel) return;
    if (Worker && !GetPawn()) EmergencyReturn();
    if (!Worker) Worker = Cast<ADemolitionCharacter>(GetPawn());
    if (!Worker || !GetPawn()) return;
    AutoSaveDelay += Dt;
    if (AutoSaveDelay >= 12 && SavedSequence != Save->State->CommitSeq)
    {
        AutoSaveDelay = 0;
        if (Save->SaveNow()) SavedSequence = Save->State->CommitSeq;
        else Site->Message(TEXT("自动保存失败，请按 F5 重试"));
    }
    if (bMenu) return;
    if (PlayerCameraManager)
    {
        PlayerCameraManager->ViewPitchMin=-83;
        PlayerCameraManager->ViewPitchMax=Driving() ? 65 : 83;
    }
    if (bLeavingCab && Driving())
    {
        Machine->Tracks->Throttle=Machine->Tracks->Turn=0;
        Machine->Tracks->Speed=FMath::FInterpConstantTo(Machine->Tracks->Speed,0.f,Dt,1800.f);
        if (FMath::Abs(Machine->Tracks->Speed)>3) return;
        bLeavingCab=false;
        PossessionSwitch();
        return;
    }
    auto Axis = [&](FKey Positive, FKey Negative) { return float(IsInputKeyDown(Positive))-float(IsInputKeyDown(Negative)); };
    const float Forward = Axis(EKeys::W,EKeys::S), Side = Axis(EKeys::D,EKeys::A);
    if (Driving())
    {
        if (IsInputKeyDown(EKeys::SpaceBar)) Machine->Tracks->Brake();
        else { Machine->Tracks->Throttle = Forward; Machine->Tracks->Turn = Side; }
        Machine->Control(Dt,Axis(EKeys::L,EKeys::J),Axis(EKeys::I,EKeys::K),Axis(EKeys::U,EKeys::O),Axis(EKeys::N,EKeys::M));
        if (Machine->GetActorLocation().Z < SafeWorker.Z-1200) Summon();
    }
    else
    {
        Worker->Walk(Forward,Side,IsInputKeyDown(EKeys::LeftShift));
        if (Forward || Side || IsInputKeyDown(EKeys::SpaceBar)) bWorkCrouch=false;
        if (bWorkCrouch || IsInputKeyDown(EKeys::LeftControl)) Worker->Crouch();
        else Worker->UnCrouch();

        if (PendingTool && !Worker->Busy()) { const int32 Tier = PendingTool; PendingTool = 0; Choose(Tier); }
        if (IsInputKeyDown(EKeys::LeftMouseButton) && !Worker->Busy()) Worker->Strike(false);
        if (Worker->GetActorLocation().Z < SafeWorker.Z-800) TravelToPad(Save->State->SpawnPad);
    }
    RefreshTarget();
    FocusDelay -= Dt;
    if (FocusDelay <= 0)
    {
        UpdateDecks();
        if (!Driving() && !Save->bPreview) CheckPassages();
        FocusDelay = .065f;
    }
}

void ADemolitionPlayerController::RefreshTarget()
{
    FVector Eye;
    FRotator View;
    GetPlayerViewPoint(Eye,View);
    FHitResult Hit;
    const bool Vehicle=Driving();
    const auto& Spec=UDemolitionCatalog::Tool(Vehicle ? 4 : Worker->CurrentTier);
    const bool NearHand=!Vehicle && Site->AimHand(Worker,Eye,View.Vector(),Spec.Tier,Hit);
    if (!NearHand) GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+View.Vector()*5500,DemolitionTrace,
        FCollisionQueryParams(SCENE_QUERY_STAT(DemolitionFocus),false,GetPawn()));
    Focus=Cast<ADestructibleAssetActor>(Hit.GetActor());
    RangeShortfall=0;
    if (Focus && !NearHand)
    {
        RangeShortfall = Vehicle ? Machine->Shortfall(Hit.ImpactPoint) :
            FMath::Max(.01f,float(Hit.Distance-Spec.ReachCm));
    }
}

void ADemolitionPlayerController::ToggleMenu()
{
    bMenu = !bMenu;
    bLeavingCab=false;
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("UI",bMenu ? "UI_Open" : "UI_Close");
    if (!bMenu && bSettingsDirty)
    {
        if (Save->SaveNow()) bSettingsDirty=false;
        else Site->Message(TEXT("设置保存失败，请按 F5 重试"));
    }
    PendingTool = 0;
    if (Worker) { Worker->CancelAction(); Worker->GetCharacterMovement()->StopMovementImmediately(); }
    if (Machine) Machine->StopWork();
    bShowMouseCursor = bMenu;
    if (Overlay) Overlay->SetVisibility(bMenu ? EVisibility::Visible : EVisibility::HitTestInvisible);
    if (bMenu) SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    else CaptureGameMouse();
}

void ADemolitionPlayerController::Choose(int32 Tier)
{
    if (Tier < 1 || Tier > 4 || !Worker) return;
    if (!Save->State->Owns(Tier))
    {
        const auto& Tool = UDemolitionCatalog::Tool(Tier);
        Site->Message(FString::Printf(TEXT("%s  %s   按 B 购买"),*Tool.Label,*UDemolitionCatalog::Money(Tool.PriceGold)));

        return;
    }
    if (Tier == 4) { Summon(); return; }
    if (Driving()) { Site->Message(TEXT("请先按 E 下车")); return; }
    if (Worker->Busy()) { PendingTool = Tier; return; }
    if (Bank->Select(Tier)) Worker->SetTool(Tier);
}

void ADemolitionPlayerController::MenuAction(int32 Index)
{
    if (!Bank || bTravel) return;
    if (Index == 0) { ToggleMenu(); return; }
    if (Index >= 1 && Index <= 4)
    {
        if (!Save->State->Owns(Index))
        {
            if (!Bank->Purchase(Index))
            {
                const int64 Missing = UDemolitionCatalog::Tool(Index).PriceGold-Save->State->WalletGold;
                Site->Message(!Save->State->Owns(Index-1) ? TEXT("请先解锁上一级装备") :
                    FString::Printf(TEXT("还差 %s"),*UDemolitionCatalog::Money(Missing)));
                return;
            }
            if (!Save->SaveNow())
            {
                Save->State->WalletGold += UDemolitionCatalog::Tool(Index).PriceGold;
                Save->State->OwnedMask &= ~(1 << (Index-1));
                Site->Message(TEXT("保存失败，购买已撤销"));
                return;
            }
            GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Upgrade","UI_Upgrade");
        }
        if (bMenu) ToggleMenu();
        Choose(Index);
    }
    else if (Index == 40 && !Save->bPreview)
    {
        if (TravelToTarget() && bMenu) ToggleMenu();
    }
    else if (Index >= 20 && Index < 23) TravelToMap(Index-20);
    else if (Index >= 30 && Index < 33)
    {
        if (TravelToPad(Index-30) && bMenu) ToggleMenu();
    }
    else if (Index == 10)
    {
        const bool Saved=Save->SaveNow();
        if (Saved) GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("UI","UI_Save");
        Site->Message(Saved ? TEXT("进度已保存") : TEXT("保存失败，已保留旧档"));
    }
    else if (Index == 11)
    {
        if (Save->LoadLatest()) ReloadMap();
        else Site->Message(TEXT("未找到有效存档"));
    }
    else if (Index == 12 && Worker)
    {
        if (Driving()) { Site->Message(TEXT("请先下车集中残骸")); return; }
        Site->Recall(Worker->GetActorLocation()+Worker->GetActorForwardVector()*130-FVector(0,0,88));
        if (bMenu) ToggleMenu();
    }
}

void ADemolitionPlayerController::ReloadMap()
{
    bTravel = true;
    if (Worker) Worker->CancelAction();
    if (Machine) Machine->StopWork();
    const FString Path = Save->bPreview ? TEXT("/Engine/Maps/Entry") : Save->MapPackage(Save->State->CurrentMap);
    UGameplayStatics::OpenLevel(this,FName(*Path));
}

void ADemolitionPlayerController::TravelToMap(int32 Map)
{
    if (Map < 0 || Map > 2 || bTravel) return;
    const int32 OldMap = Save->State->CurrentMap, OldPad = Save->State->SpawnPad;
    Save->State->CurrentMap = Map;
    Save->State->SpawnPad = 0;
    if (Save->SaveNow()) ReloadMap();
    else
    {
        Save->State->CurrentMap = OldMap;
        Save->State->SpawnPad = OldPad;
        Site->Message(TEXT("存档失败，已取消换图"));
    }
}

bool ADemolitionPlayerController::MachinePad(FTransform& Out, int32 Required) const
{
    FCollisionQueryParams Params(SCENE_QUERY_STAT(MachinePad),false,Machine);
    double Best = DBL_MAX;
    for (TActorIterator<ADemolitionWorkPad> It(GetWorld()); It; ++It)
    {
        if (!It->bVehicle || (Required >= 0 && It->Index != Required)) continue;
        const FVector P = It->GetActorLocation()+FVector(0,0,56);
        const double D = FVector::DistSquared(P,GetPawn()->GetActorLocation());
        if (D >= Best) continue;
        const FQuat Q = It->GetActorQuat();
        if (GetWorld()->OverlapBlockingTestByChannel(P,Q,ECC_Pawn,FCollisionShape::MakeBox(ADemolitionExcavatorPawn::Extents()),Params)) continue;
        FHitResult Ground;
        if (!GetWorld()->LineTraceSingleByChannel(Ground,P,P-FVector(0,0,70),ECC_Visibility,Params) || Ground.ImpactNormal.Z < FMath::Cos(FMath::DegreesToRadians(42.))) continue;
        Out = FTransform(Q,P);
        Best = D;
    }
    return Best < DBL_MAX;
}

void ADemolitionPlayerController::Summon()
{
    if (!Save->State->Owns(4)) return;
    FTransform Pad;
    if (!MachinePad(Pad)) { Site->Message(TEXT("工作位被占用，请先清理")); return; }
    if (!IsValid(Machine))
    {
        FActorSpawnParameters Params;
        Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
        Machine = GetWorld()->SpawnActor<ADemolitionExcavatorPawn>(ADemolitionExcavatorPawn::StaticClass(),Pad,Params);
    }
    else
    {
        Machine->ResetPose();
        Machine->SetActorTransform(Pad,false,nullptr,ETeleportType::TeleportPhysics);
    }
    Site->Message(!Machine ? TEXT("无法部署挖掘机") : Driving() ? TEXT("已复位") : TEXT("挖掘机就位   靠近驾驶室按 E 上车"),4);
}

bool ADemolitionPlayerController::CanStand(FVector Position, FVector& Out, bool bCheckPath) const
{
    float R,H;
    Worker->GetCapsuleComponent()->GetScaledCapsuleSize(R,H);
    H = FMath::Max(H,GetDefault<ADemolitionCharacter>()->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight());
    FCollisionQueryParams Params(SCENE_QUERY_STAT(ExitGround),false,Worker);
    FHitResult Hit;
    if (!GetWorld()->LineTraceSingleByChannel(Hit,Position+FVector(0,0,135),Position-FVector(0,0,170),ECC_WorldStatic,Params)
        || Hit.ImpactNormal.Z < .74 || FMath::Abs(Hit.ImpactPoint.Z-Position.Z) > 72) return false;
    Out = Hit.ImpactPoint+FVector(0,0,H+3);
    const auto Shape = FCollisionShape::MakeCapsule(R,H);
    if (GetWorld()->OverlapBlockingTestByChannel(Out,FQuat::Identity,ECC_Pawn,Shape,Params)) return false;
    if (!bCheckPath) return true;
    Params.AddIgnoredActor(Machine);
    return !GetWorld()->SweepTestByChannel(Machine->Seat->GetComponentLocation(),Out,FQuat::Identity,ECC_Pawn,Shape,Params);
}

bool ADemolitionPlayerController::PossessionSwitch()
{
    if (!Worker || !IsValid(Machine) || !Save->State->Owns(4))
    {
        Site->Message(TEXT("解锁后按 4 召唤挖掘机"));
        return false;
    }
    if (!Driving())
    {
        if (GetPawn() != Worker || Machine->GetController() || Worker->Busy() ||
            FVector::Dist(Worker->GetActorLocation(),Machine->Entry->GetComponentLocation()) > 315)
        {
            Site->Message(TEXT("请靠近驾驶室入口并结束挥击"));
            return false;
        }
        SafeWorker = Worker->GetActorLocation();
        Worker->CancelAction();
        Worker->UnCrouch();
        Worker->GetCharacterMovement()->StopMovementImmediately();
        Worker->SetActorEnableCollision(false);
        Worker->SetActorHiddenInGame(true);
        Possess(Machine);
        if (!Driving()) { EmergencyReturn(); return false; }
        Worker->AttachToComponent(Machine->Seat,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Excavator","Excavator_Enter",Machine->Seat->GetComponentLocation());
        SetControlRotation(FRotator(-16,Machine->GetActorRotation().Yaw,0));
        return true;
    }
    Machine->StopWork();
    FVector Exit;
    bool Found = false;
    for (const FVector& Offset : { FVector(30,-238,0),FVector(30,238,0),FVector(-295,0,0) })
        if (CanStand(Machine->Chassis->GetComponentTransform().TransformPosition(Offset),Exit,true)) { Found = true; break; }
    if (!Found) { Site->Message(TEXT("出口被挡住，请移动车辆或按 R 复位")); return false; }
    Worker->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
    if (Worker->SetActorLocation(Exit,false,nullptr,ETeleportType::TeleportPhysics)) Possess(Worker);
    if (GetPawn() != Worker)
    {
        Possess(Machine);
        if (Driving()) Worker->AttachToComponent(Machine->Seat,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        else EmergencyReturn();
        return false;
    }
    Worker->SetActorHiddenInGame(false);
    Worker->SetActorEnableCollision(true);
    SetControlRotation(FRotator(0,Machine->GetActorRotation().Yaw,0));
    GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("Excavator","Excavator_Exit",Exit);
    SafeWorker = Exit;
    return true;
}

void ADemolitionPlayerController::EmergencyReturn()
{
    Worker->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
    Worker->SetActorLocation(SafeWorker,false,nullptr,ETeleportType::TeleportPhysics);
    Worker->SetActorHiddenInGame(false);
    Worker->SetActorEnableCollision(true);
    Possess(Worker);
    TravelToPad(Save->State->SpawnPad);
}

bool ADemolitionPlayerController::TravelToPad(int32 Pad)
{
    if (!Worker || !GetPawn()) return false;
    if (Pad==2) UpdateDecks(true);
    const bool InCab = Driving();
    FTransform To;
    if (InCab && !MachinePad(To,Pad)) { UpdateDecks(); Site->Message(TEXT("此处没有空闲车辆工作位")); return false; }
    for (TActorIterator<ADemolitionWorkPad> It(GetWorld()); It; ++It)
    {
        if (It->Index != Pad || It->bVehicle) continue;
        FVector Ground;
        if (!CanStand(It->GetActorLocation(),Ground,false)) continue;
        if (InCab)
        {
            Machine->ResetPose();
            Machine->SetActorTransform(To,false,nullptr,ETeleportType::TeleportPhysics);
        }
        else
        {
            Worker->CancelAction();
            Worker->GetCharacterMovement()->StopMovementImmediately();
            Worker->SetActorLocation(Ground,false,nullptr,ETeleportType::TeleportPhysics);
        }
        SafeWorker = Ground;
        bWorkCrouch=false;
        SetControlRotation(FRotator(InCab ? -16 : 0,It->GetActorRotation().Yaw,0));
        Save->State->SpawnPad = Pad;
        UpdateDecks();
        ++Save->State->CommitSeq;
        GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>()->Cue("UI","UI_Travel");
        Site->Message(TEXT("已到达  ")+UDemolitionCatalog::PadLabel(Pad,Save->bPreview ? -1 : Save->State->CurrentMap));
        return true;
    }
    UpdateDecks();
    Site->Message(TEXT("落点被占用，已保留当前位置"));
    return false;
}
