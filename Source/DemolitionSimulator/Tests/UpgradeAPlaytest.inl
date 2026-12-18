// Included inside the standalone DS5 driver to share its real input, pose and timing helpers.
// Tap only this UE device's main submix, before any hardware output.
struct FUpgradeMeter final : public ISubmixBufferListener
{
    FCriticalSection Guard;
    double Squares=0;
    float Peak=0;
    float ActionPeak=0;
    int32 Clipped=0,ActionStart=INDEX_NONE;
    int32 Rate=0, Channels=0;
    TArray<int16> PCM;
    virtual void OnNewSubmixBuffer(const USoundSubmix*,float* In,int32 Num,int32 Ch,int32 Hz,double) override
    {
        FScopeLock Lock(&Guard);
        Rate=Hz;
        Channels=Ch;
        if (PCM.Num()>Hz*Ch*45) return;
        for (int32 I=0; I<Num; ++I)
        {
            Peak=FMath::Max(Peak,FMath::Abs(In[I]));
            if (ActionStart>=0 && PCM.Num()-ActionStart<Hz*Ch*2) ActionPeak=FMath::Max(ActionPeak,FMath::Abs(In[I]));
            if (FMath::Abs(In[I])>=.99f) ++Clipped;
            Squares+=In[I]*In[I];
            PCM.Add(int16(FMath::Clamp(In[I],-1.f,1.f)*32767));
        }
    }
    virtual bool IsRenderingAudio() const override { return true; }
};
static TSharedPtr<FUpgradeMeter,ESPMode::ThreadSafe> Mixer;
static void BeginSoundWindow()
{
    if (!Mixer) return;
    FScopeLock Lock(&Mixer->Guard);
    Mixer->ActionStart=Mixer->PCM.Num();
    Mixer->ActionPeak=0;
}
static bool Benchmark=false;
static int32 ShotCount=0;
static uint64 BreakFrame=0;
static double BrokenAt=-1;
static TArray<FString> FrameLog;

static void PhotoA(const TCHAR* Name)
{
    if (Benchmark || FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio"))) return;
    auto* V=PC()->GetWorld()->GetGameViewport();
    if (!Check(V && V->Viewport->GetSizeXY()==FIntPoint(1600,900) && V->ViewModeIndex==VMI_Lit,TEXT("lit 1600x900"))) return;
    FScreenshotRequest::RequestScreenshot(Folder/FString(Name),true,false,false,FIntRect(),true);
    ++ShotCount;
    Event(TEXT("upgrade_capture"),Name);
}

static void FinishUpgrade()
{
    auto* Audio=PC()->GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
    auto Data=MakeShared<FJsonObject>();
    if (Mixer)
    {
        auto* Device=PC()->GetWorld()->GetAudioDeviceRaw();
        Device->UnregisterSubmixBufferListener(Mixer.ToSharedRef(),Device->GetMainSubmixObject());
        FScopeLock Lock(&Mixer->Guard);
        Data->SetNumberField(TEXT("mix_peak"),Mixer->Peak);
        Data->SetNumberField(TEXT("action_start"),Mixer->ActionStart);
        Data->SetNumberField(TEXT("action_peak"),Mixer->ActionPeak);
        Data->SetNumberField(TEXT("clip_samples"),Mixer->Clipped);
        Data->SetNumberField(TEXT("master_volume"),Account()->MasterVolume);
        Data->SetNumberField(TEXT("destruction_volume"),Account()->DestructionVolume);
        Data->SetNumberField(TEXT("mix_rms"),FMath::Sqrt(Mixer->Squares/FMath::Max(1,Mixer->PCM.Num())));
        Data->SetNumberField(TEXT("mix_rate"),Mixer->Rate);
        Data->SetNumberField(TEXT("mix_channels"),Mixer->Channels);
        if (Mixer->PCM.Num())
            FFileHelper::SaveArrayToFile(MakeArrayView(reinterpret_cast<const uint8*>(Mixer->PCM.GetData()),Mixer->PCM.Num()*2),
                *(Folder/(Code()+TEXT("_mix.pcm"))));
    }
    Data->SetNumberField(TEXT("pid"),FPlatformProcess::GetCurrentProcessId());
    Data->SetStringField(TEXT("gpu"),GRHIAdapterName);
    Data->SetStringField(TEXT("rhi"),GDynamicRHI->GetName());
    Data->SetNumberField(TEXT("loaded"),Audio->Loaded());
    Data->SetBoolField(TEXT("device"),PC()->GetWorld()->GetAudioDeviceRaw()!=nullptr);
    Data->SetNumberField(TEXT("peak_voices"),Audio->PeakVoices);
    Data->SetNumberField(TEXT("limited"),Audio->Limited);
    Data->SetNumberField(TEXT("wave_ticks"),Site()->WaveTicks);
    Data->SetNumberField(TEXT("chain_count"),Site()->StructuralBreaks);
    Data->SetNumberField(TEXT("chain_gold"),Site()->StructuralGold);
    Data->SetNumberField(TEXT("peak_launches"),Site()->PeakLaunches);
    Data->SetNumberField(TEXT("peak_roots"),Site()->PeakRoots);
    Data->SetNumberField(TEXT("break_frame"),BreakFrame);
    Data->SetNumberField(TEXT("captures"),ShotCount);
    auto Counts=[](const TMap<FName,int32>& In)
    {
        auto Out=MakeShared<FJsonObject>();
        for (const auto& Pair : In) Out->SetNumberField(Pair.Key.ToString(),Pair.Value);
        return Out;
    };
    Data->SetObjectField(TEXT("played"),Counts(Audio->Played));
    Data->SetObjectField(TEXT("requested"),Counts(Audio->Requested));
    FString Json;
    FJsonSerializer::Serialize(Data,TJsonWriterFactory<>::Create(&Json));
    const FString Run=Benchmark ? TEXT("Benchmark") : Code();
    Check(FFileHelper::SaveStringToFile(Json,*(Folder/(Run+TEXT("_events.json"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("write counts"));
    if (Map()==2)
    {
        Check(FFileHelper::SaveStringArrayToFile(FrameLog,*(Folder/(Run+TEXT("_frames.csv"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("write trace"));
        Check(Site()->StructuralBreaks==56 && Site()->StructuralGold==9974 && Site()->WaveTicks>1 &&
              Site()->PeakLaunches<=UDemolitionWorldSubsystem::MaxLaunches && Account()->Supports.IsEmpty(),TEXT("all 56 paid, caps and queue drained"));
    }
    Check(Account()->Validate(*PC()->Save->Catalog),TEXT("valid isolated ledger"));
    Check(Audio->Loaded()==119 && (Benchmark || Audio->Played.Num()>0),TEXT("bank loaded and audio active"));
    if (Failed) return;
    UE_LOG(LogTemp,Display,TEXT("DSA_PASS %s"),*Run);
    Leaving=true;
    FPlatformMisc::RequestExitWithStatus(false,0);
}

static void ReviewHands()
{
    const FName Pane("BM.Exhibit.BM_12.0001");
    After(.14f,TEXT("inject raw mouse axes"),[](){
        PC()->SetControlRotation(FRotator::ZeroRotator);
        const auto Device=FInputDeviceId::CreateFromInternalId(0);
        PC()->InputKey(FInputKeyEventArgs(nullptr,Device,EKeys::MouseX,240.f,.01f,1,FPlatformTime::Cycles64()));
        PC()->InputKey(FInputKeyEventArgs(nullptr,Device,EKeys::MouseY,120.f,.01f,1,FPlatformTime::Cycles64()));
    });
    After(.12f,TEXT("measure Enhanced Input"),[](){
        const auto Actual=PC()->GetControlRotation().GetNormalized();
        const auto Expected=FPC::LookDegrees({240,120},1,false);
        UE_LOG(LogTemp,Display,TEXT("DSA_LOOK yaw=%.5f pitch=%.5f expected=%.5f / %.5f"),Actual.Yaw,Actual.Pitch,Expected.X,Expected.Y);
        Check(FMath::Abs(Actual.Yaw-Expected.X)<.04 && FMath::Abs(Actual.Pitch-Expected.Y)<.04,TEXT("mouse counts reach controller 1:1"));
    });
    Locate(Pane);
    After(.55f,TEXT("step away from glass"),[Pane](){
        auto* W=PC()->Worker.Get();
        Check(W->LeftHand->GetStaticMesh() && W->RightHand->GetStaticMesh() && W->LeftArm->GetStaticMesh() &&
            W->RightArm->GetStaticMesh() && W->LeftHand->GetStaticMesh()!=W->RightHand->GetStaticMesh(),TEXT("independent gloves and sleeves"));
        const FVector Eye=W->Camera->GetComponentLocation();
        const FVector V=Root(Pane)->WorkContact-Eye;
        W->AddActorWorldOffset(-V.GetSafeNormal2D()*FMath::Max(0.,158.-V.Size()),true);
        PC()->SetControlRotation((Root(Pane)->WorkContact-W->Camera->GetComponentLocation()).Rotation());
        PC()->Choose(3);
        Check(!PC()->bMenu,TEXT("unowned hotkey never opens shop"));
    });
    After(2.1f,TEXT("hold left mouse"),[Pane](){
        Check(PC()->Focus==Root(Pane) && PC()->RangeShortfall==0,TEXT("glass is in range"));
        Key(EKeys::LeftMouseButton,true);
    });
    Poll(TEXT("alternate and break"),[Pane,Last=0,At=-1.](float Elapsed) mutable
    {
        const auto& P=Progress(Pane);
        if (Last!=P.LostHP)
        {
            Last=P.LostHP;
            if (Last==24) BeginSoundWindow();
            Event(TEXT("punch"),FString::Printf(TEXT("hp_loss=%d left=%d"),Last,PC()->Worker->IsLeftPunch()));
            Check(PC()->Worker->IsLeftPunch()==(Last!=24),TEXT("left, right, left"));
            if (P.DamageBP==10000) { At=Now(); Key(EKeys::LeftMouseButton,false); }
            else if (P.DamageBP>=6500) AimAtPiece(false);
        }
        // Capture A's photograph after the hand has recoiled. For the submix test,
        // check the marker on the actual shatter tick, independent of render stalls.
        if (At>0 && (FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio")) || Now()-At>.118))
        {
            Check(Now()<Site()->MarkerEnd && Site()->bShatter,TEXT("gold break marker"));
            PhotoA(TEXT("01_NewArms_Crosshair.png"));
            return true;
        }
        Check(Elapsed<5,TEXT("glass attack timed out"));
        return false;
    });
    After(.94f,TEXT("recover hands"),[](){});
    FollowUp();
    Buy(2);
    After(.44f,TEXT("mallet grip"),[](){
        Check(Tier()==2 && PC()->Worker->ToolMesh->GetStaticMesh() && PC()->Worker->RightHand->GetStaticMesh(),TEXT("mallet grip loaded"));
        PhotoA(TEXT("Review_Mallet.png"));
        Key(EKeys::LeftMouseButton,true);
    });
    After(.10f,TEXT("stop mallet"),[](){ Key(EKeys::LeftMouseButton,false); });
    After(.65f,TEXT("return to court"),[](){ PC()->TravelToPad(0); });
    Press(EKeys::Escape);
    After(.25f,TEXT("settings"),[](){
        Check(PC()->bMenu,TEXT("Esc opened operations"));
        if (FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio"))) return;
        PC()->AdjustSetting(52,.88f);
        PC()->AdjustSetting(53,.94f);
        PC()->AdjustSetting(54,.76f);
    });
    After(2.2f,TEXT("settings screenshot"),[](){ PhotoA(TEXT("02_Settings_Menu.png")); });
    Press(EKeys::B);
    After(.42f,TEXT("close and verify"),[](){
        Check(!PC()->bMenu && Account()->MasterVolume==(FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio")) ? 1.f : .88f),TEXT("B closed operations"));
        FinishUpgrade();
    });
}

// Fast, unmeasured fixture: retire genuine FC objects through normal contact and
// payment code. No value, ownership or target HP is assigned by the driver.
static void Earn(int32 Next)
{
    TArray<FName> Keys;
    Site()->Roots.GetKeys(Keys);
    Keys.Sort(FNameLexicalLess());
    for (auto Id : Keys)
    {
        if (Account()->WalletGold>=UDemolitionCatalog::Tool(Next).PriceGold) break;
        auto* R=Root(Id);
        if (Next==2 && R->Spec.TypeId!="FC_25") continue;
        if (Next==3 && R->Spec.TypeId!="FC_12") continue;
        if (Next==4 && R->Spec.TypeId!="FC_21") continue;
        const auto P=R->IntactMesh->Bounds.Origin;
        R->Impact(Next-1,R->Spec.MaxHP,P,FVector::DownVector,0);
        for (UStaticMeshComponent* C : R->Chunks)
            R->Impact(Next-1,R->Spec.MaxHP,C->Bounds.Origin,FVector::DownVector,0,C);
    }
    PC()->MenuAction(Next);
    Check(Account()->Owns(Next),TEXT("earned and purchased ")+LexToString(Next));
}

static void ReviewMachine()
{
    const FName Base("FC.Taihe.FC_01.0025");
    After(.4f,TEXT("earn mallet"),[](){ Earn(2); });
    After(.45f,TEXT("earn sledge"),[](){ Earn(3); });
    After(.50f,TEXT("hammer grip"),[](){ PhotoA(TEXT("Review_Iron.png")); });
    After(.42f,TEXT("charge sledge"),[](){ Key(EKeys::RightMouseButton,true); });
    After(.46f,TEXT("charge meter"),[](){
        Check(PC()->Worker->ChargeLevel()>.45f && PC()->Worker->Charging(),TEXT("sledge charge"));
        if (!Benchmark) PhotoA(TEXT("Review_Sledge.png"));
    });
    After(.45f,TEXT("auto release"),[](){
        Check(!PC()->Worker->Charging() && PC()->Worker->Busy(),TEXT("automatic charged swing"));
        Key(EKeys::RightMouseButton,false);
    });
    After(1.f,TEXT("earn vehicle"),[](){ Earn(4); });
    After(.3f,TEXT("summon check"),[](){ Check(PC()->Machine!=nullptr,TEXT("vehicle at pad")); });
    Press(EKeys::E);
    After(.12f,TEXT("enter"),[](){ Check(PC()->Driving() && !PC()->Machine->bManual,TEXT("smart by default")); });
    Press(EKeys::W,.31f);
    Press(EKeys::SpaceBar);
    Press(EKeys::C);
    Press(EKeys::I,.20f);
    After(.08f,TEXT("manual hydraulics"),[](){
        Check(PC()->Machine->bManual && PC()->Machine->BoomPitch>36,TEXT("C manual boom"));
    });
    Press(EKeys::C);
    Locate(Base);
    After(.50f,TEXT("mouse target"),[Base](){
        auto* M=PC()->Machine.Get();
        // Keep all three teeth on the broad face, clear of the protruding water
        // spout to the right. That spout belongs to the support cascade itself.
        const FVector V=Root(Base)->WorkContact-FVector(0,174,52)-M->Arm->GetComponentLocation();
        PC()->SetControlRotation(V.Rotation());
        Event(TEXT("solution"),Root(Base)->WorkContact.ToString()+TEXT(" view=")+V.Rotation().ToString());
    });
    After(1.1f,TEXT("settle"),[Base](){
        UE_LOG(LogTemp,Display,TEXT("DSA_AIM focus=%s short=%.1f boom=%s base=%s"),
            PC()->Focus ? *PC()->Focus->StableId.ToString() : TEXT("none"),PC()->RangeShortfall,
            *PC()->Machine->Boom->GetComponentLocation().ToString(),*Root(Base)->IntactMesh->Bounds.Origin.ToString());
        Check(PC()->Focus==Root(Base) && PC()->RangeShortfall==0,TEXT("base under smart reticle"));
        Check(!PC()->Machine->bManual && Site()->StructuralBreaks==0,TEXT("no prior collapse"));
    });
    FrameLog.Add(TEXT("frame,wall_ms,awake_rigid_bodies,chain,launch_peak"));
    Poll(TEXT("smart bucket"),[Base,Next=-1.,Down=false,Old=0,Hits=0,Last=0.,Photo=false,Wide=false](float Elapsed) mutable
    {
        const auto& ProgressNow=Progress(Base);
        const double Wall=FPlatformTime::Seconds();
        if (Last>0) FrameLog.Add(FString::Printf(TEXT("%llu,%.6f,%d,%d,%d"),GFrameCounter,(Wall-Last)*1000.,
            Site()->AwakeDebris(),Site()->StructuralBreaks,Site()->PeakLaunches));
        Last=Wall;
        if (ProgressNow.LostHP!=Old)
        {
            Old=ProgressNow.LostHP;
            Event(TEXT("bucket_hit"),FString::Printf(TEXT("lost=%d shot=%d"),Old,Hits));
            if (Hits==1) Check(Old==1275,TEXT("aimed ground slam"));
            if (Hits==2) Check(Old==2550,TEXT("second slam"));
            if (Hits==3) Check(Old==2800,TEXT("finishing contact"));
            for (const auto& Pair : Account()->Entries)
                if (Pair.Key!=Base && Pair.Value.TypeId!="FC_12" && Pair.Value.TypeId!="FC_21" && Pair.Value.TypeId!="FC_25")
                    UE_LOG(LogTemp,Display,TEXT("DSA_NEARBY %s hp_loss=%d"),*Pair.Key.ToString(),Pair.Value.LostHP);
            if (ProgressNow.DamageBP==10000) { BreakFrame=GFrameCounter; BrokenAt=Wall; }
        }
        if (Down && Now()>Next-1.54)
        {
            Key(Hits==3 && !Benchmark ? EKeys::LeftMouseButton : EKeys::RightMouseButton,false);
            Down=false;
        }
        if (BrokenAt>0)
        {
            if (!Wide)
            {
                PC()->Machine->ToggleWideView();
                PC()->SetControlRotation(FRotator(8,PC()->Machine->GetActorRotation().Yaw-27,0));
                Wide=true;
            }
            if (!Photo && Wall-BrokenAt>.63 && Site()->StructuralBreaks>0)
            {
                PhotoA(TEXT("03_Excavator_RollingCollapse.png"));
                Photo=true;
            }
            if (Wall-BrokenAt>4.34) return true;
        }
        else if (!PC()->Machine->Busy() && !Down && Now()>=Next)
        {
            ++Hits;
            if (Hits==3) BeginSoundWindow();
            Key(Hits==3 && !Benchmark ? EKeys::LeftMouseButton : EKeys::RightMouseButton,true);
            Down=true;
            Next=Now()+1.68;
        }
        Check(Elapsed<19,TEXT("excavator failed to break FC_01.0025"));
        return false;
    });
    After(.2f,TEXT("check sweep and return"),[](){
        Check(PC()->TravelToPad(0),TEXT("safe exit pad"));
    });
    Press(EKeys::W,.15f);
    Press(EKeys::E);
    After(.45f,TEXT("rolling exit"),[](){
        Check(!PC()->Driving() && !PC()->Worker->IsHidden() && PC()->Machine->Tracks->Speed==0,TEXT("brake and exit"));
        FinishUpgrade();
    });
}

static void StartUpgrade(UWorld* World)
{
    Controller=Cast<FPC>(World->GetFirstPlayerController());
    if (!Check(PC() && PC()->Save && PC()->Worker && PC()->Site && PC()->Save->SlotPrefix.StartsWith(TEXT("DS_Audit_"))
        && GDynamicRHI && !GUsingNullRHI && World->WorldType==EWorldType::Game,TEXT("isolated rendered audit"))) return;
    Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/(FParse::Param(FCommandLine::Get(),TEXT("UpgradeC")) ? TEXT("UpgradeC/Audio") :
        FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio")) ? TEXT("UpgradeB") : TEXT("UpgradeA")));
    Visit=Account()->CurrentMap;
    Benchmark=FParse::Param(FCommandLine::Get(),TEXT("UpgradeBenchmark"));
    if (FParse::Param(FCommandLine::Get(),TEXT("UpgradeBAudio")))
    {
#if WITH_EDITOR
        FAssetCompilingManager::Get().FinishAllCompilation();
#endif
        Poll(TEXT("audio scene warmup"),[Frames=0](float E) mutable { return ++Frames>=90 && E>=4.f; });
    }
    if (auto* Device=World->GetAudioDeviceRaw(); Device && !Benchmark)
    {
        Mixer=MakeShared<FUpgradeMeter,ESPMode::ThreadSafe>();
        Mixer->PCM.Reserve(48000*2*30);
        Device->RegisterSubmixBufferListener(Mixer.ToSharedRef(),Device->GetMainSubmixObject());
    }
    if (Map()==0) ReviewHands(); else ReviewMachine();
    Tick();
}
