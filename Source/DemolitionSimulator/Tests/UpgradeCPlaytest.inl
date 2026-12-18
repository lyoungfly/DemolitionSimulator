// The v2 acceptance uses the same input, save, travel and exhaustive replay
// routines as Phase 5. All gameplay frames come from the possessed pawn.
static float CVarC(const TCHAR* Name)
{
    auto* V=IConsoleManager::Get().FindConsoleVariable(Name);
    return V ? V->GetFloat() : -1.f;
}

static void CheckLiftC(bool High,bool Temporary,const TCHAR* Reason)
{
    int32 Fixed=0,Active=0,Mobile=0;
    for (TActorIterator<AStaticMeshActor> It(PC()->GetWorld()); It; ++It)
    {
        const bool Tagged=It->ActorHasTag(TEXT("DS_ElevatedDeck"));
        const auto Legs=It->GetComponentsByTag(UStaticMeshComponent::StaticClass(),TEXT("LiftLeg"));
        if (!Tagged && Legs.IsEmpty()) continue;
        const bool On=!It->IsHidden();
        Check(On==It->GetActorEnableCollision() && (!On || !Legs.IsEmpty()),TEXT("deck collision and visible hydraulic sections"));
        if (Tagged) { ++Fixed; Active+=On; }
        else Mobile+=On;
    }
    Event(TEXT("deck"),FString::Printf(TEXT("reason=%s fixed=%d high=%d mobile=%d expected_mobile=%d"),Reason,Fixed,Active,Mobile,Temporary));
    Check(Fixed==1 && Active==int32(High) && Mobile==int32(Temporary),TEXT("only requested deck active"));
}

static void CheckSettingsC()
{
    const auto* S=Account();
    Event(TEXT("persist"),FString::Printf(TEXT("sensitivity=%.2f master=%.2f destruction=%.2f vehicle=%.2f preset=%d screen=%.0f hand=%d invert=%d"),
        S->MouseSensitivity,S->MasterVolume,S->DestructionVolume,S->VehicleVolume,S->VisualQuality,CVarC(TEXT("r.ScreenPercentage")),S->SelectedHandTool,S->bInvertY));
    Check(FMath::IsNearlyEqual(S->MouseSensitivity,1.32f,.0001f) && S->MasterVolume==.88f &&
        S->DestructionVolume==.94f && S->VehicleVolume==.76f && S->bInvertY && S->VisualQuality==1 &&
        CVarC(TEXT("r.ScreenPercentage"))==85 && S->SelectedHandTool==3 && Tier()==3 && S->OwnedMask==15,
        TEXT("non-default preferences and equipment after disk restore/travel"));
}

static void ShotC(const TCHAR* File,bool Menu=false)
{
    auto* View=PC()->GetWorld()->GetGameViewport();
    if (!Check(View->ViewModeIndex==VMI_Lit && View->Viewport->GetSizeXY()==FIntPoint(1920,1080) &&
        PC()->GetViewTarget()==PC()->GetPawn() && PC()->bMenu==Menu && !FScreenshotRequest::IsScreenshotRequested() &&
        CVarC(TEXT("r.ScreenPercentage"))==100 && CVarC(TEXT("r.AntiAliasingMethod"))==4 &&
        CVarC(TEXT("r.DynamicGlobalIlluminationMethod"))==1 && CVarC(TEXT("r.ReflectionMethod"))==1 &&
        CVarC(TEXT("r.Shadow.Virtual.Enable"))==1,TEXT("native player view, Lumen + VSM + TSR"))) return;
    Event(TEXT("capture"),FString::Printf(TEXT("file=%s.png menu=%d target=%s marker=%d shatter=%d pose=%s"),
        File,Menu,*TargetId.ToString(),Now()<Site()->MarkerEnd,Site()->bShatter,*PC()->GetControlRotation().ToString()));
    FScreenshotRequest::RequestScreenshot(Folder/(FString(File)+TEXT(".png")),true,false,false,FIntRect(),true);
    Skip=2;
}

static void GroundC()
{
    After(.25f,TEXT("arrival on foot"),[](){
        CheckLiftC(false,false,TEXT("spawn"));
        Check(!PC()->Driving() && !Account()->SpawnPad && PC()->Worker->GetCharacterMovement()->IsMovingOnGround(),
            TEXT("ground entrance"));
        if (Account()->VisualQuality)
        {
            PC()->ToggleMenu();
            PC()->AdjustSetting(55,0);
            PC()->ToggleMenu();
        }
        TargetId=NAME_None;
        if (Map()==2) PC()->SetControlRotation(FRotator(16,9,0));
    });
    Poll(TEXT("native render warmup"),[Frames=0](float E) mutable {return ++Frames>90 && E>=4.f;});
    After(.05f,TEXT("native renderer"),[](){
        auto* W=PC()->GetWorld();
        const auto Size=W->GetGameViewport()->Viewport->GetSizeXY();
        Check(W->GetFeatureLevel()==ERHIFeatureLevel::SM6 && FString(GDynamicRHI->GetName())==TEXT("D3D12") &&
            Size==FIntPoint(1920,1080) && CVarC(TEXT("r.Lumen.DiffuseIndirect.Allow"))==1 &&
            CVarC(TEXT("r.Lumen.Reflections.Allow"))==1 && CVarC(TEXT("r.GenerateMeshDistanceFields"))==1,TEXT("D3D12 SM6 software Lumen"));
        Event(TEXT("render"),FString::Printf(TEXT("width=%d height=%d sm6=1 gi=%.0f reflections=%.0f vsm=%.0f aa=%.0f screen=%.0f pages=%.0f first=%.0f"),
            Size.X,Size.Y,CVarC(TEXT("r.DynamicGlobalIlluminationMethod")),CVarC(TEXT("r.ReflectionMethod")),CVarC(TEXT("r.Shadow.Virtual.Enable")),
            CVarC(TEXT("r.AntiAliasingMethod")),CVarC(TEXT("r.ScreenPercentage")),CVarC(TEXT("r.Shadow.Virtual.MaxPhysicalPages")),
            CVarC(TEXT("r.Shadow.Virtual.Clipmap.FirstLevel"))));
        if (Map()==2)
        {
            Check(Tier()==3 && FVector::Dist2D(PC()->Worker->GetActorLocation(),FVector(-6400,0,0))<5,TEXT("unmoved Taihe start with sledge"));
            Event(TEXT("ground_pose"),PC()->Worker->GetActorLocation().ToString());
            ShotC(TEXT("05_FC_Live_Facade_Clean_1080p"));
        }
    });
    After(.45f,TEXT("PNG flush"),[](){});
    Poll(TEXT("240 uninterrupted player frames"),[Last=0.,Rows=TArray<FString>()](float) mutable {
        const double Wall=FPlatformTime::Seconds();
        if (Last>0) Rows.Add(FString::Printf(TEXT("%llu,%.6f"),GFrameCounter,(Wall-Last)*1000.));
        else FFileHelper::SaveStringToFile(Code(),*(Folder/(Code()+TEXT(".sampling"))));
        Last=Wall;
        if (Rows.Num()<240) return false;
        IFileManager::Get().Delete(*(Folder/(Code()+TEXT(".sampling"))));
        Rows.Insert(TEXT("frame,wall_ms"),0);
        return Check(FFileHelper::SaveStringArrayToFile(Rows,*(Folder/(Code()+TEXT("_steady.csv"))),
            FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM),TEXT("steady trace"));
    });
    if (Map()==2)
    {
        Press(EKeys::B);
        After(.65f,TEXT("settings panel"),[](){ ShotC(TEXT("07_Settings_2_0_1080p"),true); });
        Press(EKeys::B);
    }
    Press(EKeys::W,.27f);
    After(.33f,TEXT("walk"),[](){
        CheckLiftC(false,false,TEXT("walk"));
        Check(PC()->TravelToPad(2),TEXT("take high work pad"));
    });
    After(.45f,TEXT("high"),[](){
        CheckLiftC(true,false,TEXT("high"));
        Check(PC()->TravelToPad(0),TEXT("return to entrance"));
    });
    After(.4f,TEXT("return"),[](){CheckLiftC(false,false,TEXT("return"));});
}

static void PunchC()
{
    const FName Id("BM.Exhibit.BM_12.0001");
    Locate(Id);
    After(.3f,TEXT("frame glass"),[Id](){
        auto* W=PC()->Worker.Get();
        const FVector Offset=Root(Id)->WorkContact-W->Camera->GetComponentLocation();
        W->AddActorWorldOffset(-Offset.GetSafeNormal2D()*FMath::Max(0.,166.-Offset.Size()),true);
        PC()->SetControlRotation((Root(Id)->WorkContact-W->Camera->GetComponentLocation()).Rotation());
    });
    After(2.2f,TEXT("alternate hands"),[Id](){
        Check(PC()->Focus==Root(Id) && !PC()->RangeShortfall && Tier()==1,TEXT("fists can reach case"));
        Key(EKeys::LeftMouseButton,true);
    });
    Poll(TEXT("punch through case"),[Id,Last=0,At=-1.](float E) mutable {
        const auto& P=Progress(Id);
        if (P.LostHP!=Last)
        {
            Check(P.LostHP==Last+12 && PC()->Worker->IsLeftPunch()==(Last!=12),TEXT("left right left"));
            Last=P.LostHP;
            Event(TEXT("punch"),FString::Printf(TEXT("hp_loss=%d left=%d"),Last,PC()->Worker->IsLeftPunch()));
            if (P.DamageBP==10000) { At=Now(); Key(EKeys::LeftMouseButton,false); }
            else if (P.DamageBP>=6500) AimAtPiece(false);
        }
        if (At>0 && Now()-At>=.096)
        {
            Check(Now()<Site()->MarkerEnd && Site()->bShatter && !Site()->Popups.IsEmpty() && Site()->AwakeDebris()>0,
                TEXT("gold X, debris and cash"));
            ShotC(TEXT("01_BM_Live_Punch_1080p"));
            return true;
        }
        Check(E<7,TEXT("punch timeout"));
        return false;
    });
    After(.65f,TEXT("fists recovered"),[](){});
}

static void EastC()
{
    const FName Id("WH.East.WH_14.0003");
    Locate(Id);
    Press(EKeys::Three);
    After(.3f,TEXT("step back into east room"),[Id](){
        auto* W=PC()->Worker.Get();
        const FVector To=Root(Id)->WorkContact+FVector(-229,110,0);
        W->AddActorWorldOffset((To-W->GetActorLocation())*FVector(1,1,0),true);
        PC()->SetControlRotation((Root(Id)->IntactMesh->Bounds.Origin+FVector(0,0,16)-W->Camera->GetComponentLocation()).Rotation());
    });
    After(2.1f,TEXT("east room sight"),[Id](){
        Check(PC()->Focus==Root(Id) && Tier()==3 && !PC()->RangeShortfall,TEXT("marble bust under reticle"));
        Key(EKeys::LeftMouseButton,true);
    });
    After(.095f,TEXT("single hit"),[](){Key(EKeys::LeftMouseButton,false);});
    After(.96f,TEXT("charge"),[Id](){
        Check(Progress(Id).LostHP==180,TEXT("normal hammer contact"));
        Key(EKeys::RightMouseButton,true);
    });
    After(.52f,TEXT("charge meter"),[](){
        Check(PC()->Worker->Charging() && PC()->Worker->ChargeLevel()>.55f,TEXT("visible charge"));
        ShotC(TEXT("EastRoom_Charge"));
    });
    Poll(TEXT("shatter bust"),[Id,At=-1.](float E) mutable {
        if (Progress(Id).DamageBP==10000 && At<0) {At=Now(); Key(EKeys::RightMouseButton,false);}
        if (At>0 && Now()-At>.145)
        {
            Check(Site()->bShatter && Now()<Site()->MarkerEnd && Site()->AwakeDebris()>0,TEXT("sledge and marble"));
            ShotC(TEXT("03_WH_Live_EastRoom_1080p"));
            return true;
        }
        Check(E<5,TEXT("bust timeout"));
        return false;
    });
    After(1.f,TEXT("recovery"),[](){});
}

static void SmartC(FName Id,const TCHAR* Photo,double Yaw,double Pitch)
{
    Locate(Id);
    After(.45f,TEXT("aim bucket"),[Id](){
        auto* M=PC()->Machine.Get();
        const FVector Offset=Map()==2 ? FVector(0,174,52) : FVector::ZeroVector;
        PC()->SetControlRotation((Root(Id)->WorkContact-Offset-M->Arm->GetComponentLocation()).Rotation());
    });
    After(1.2f,TEXT("smart reticle"),[Id](){
        Event(TEXT("aim"),FString::Printf(TEXT("requested=%s actual=%s short=%.2f manual=%d"),*Id.ToString(),
            PC()->Focus ? *PC()->Focus->StableId.ToString() : TEXT("none"),PC()->RangeShortfall,PC()->Machine->bManual));
        Check(!PC()->Machine->bManual && PC()->Focus==Root(Id) && PC()->RangeShortfall<1,TEXT("smart target is reachable"));
    });
    Poll(TEXT("smart ")+Id.ToString(),[Id,Photo,Yaw,Pitch,Old=0,Down=false,Next=-1.,At=-1.,Taken=false,Complete=false,KeyUsed=EKeys::RightMouseButton](float E) mutable {
        const auto& P=Progress(Id);
        if (P.LostHP!=Old)
        {
            Old=P.LostHP;
            Event(TEXT("bucket_hit"),FString::Printf(TEXT("id=%s lost_hp=%d damage_bp=%d heavy=%d"),*Id.ToString(),Old,P.DamageBP,KeyUsed==EKeys::RightMouseButton));
            if (P.DamageBP==10000)
            {
                At=Now();
                if (Photo)
                {
                    PC()->Machine->ToggleWideView();
                    PC()->SetControlRotation(FRotator(Pitch,PC()->Machine->GetActorRotation().Yaw+Yaw,0));
                }
            }
        }
        if (Down && Now()>Next-1.54) {Key(KeyUsed,false); Down=false;}
        if (At>=0)
        {
            if (Photo && !Taken && Now()-At>(Map()==2 ? .88 : .64) && (Map()==2 ? Site()->StructuralBreaks==56 : Site()->StructuralBreaks>0))
            {
                Check(Site()->AwakeDebris()>0 && !PC()->Machine->bManual && Site()->Combo>0,TEXT("live smart collapse"));
                ShotC(Photo);
                Taken=true;
            }
            if (Map()==2 && Taken && !Complete && Now()-At>1.31 && !FScreenshotRequest::IsScreenshotRequested())
            {
                ShotC(TEXT("FC_WaveComplete"));
                Complete=true;
            }
            if ((!Photo || Taken) && Now()-At>(Map()==2 ? 4.4 : 2.4) && !PC()->Machine->Busy()) return true;
        }
        else if (!Down && Now()>=Next && !PC()->Machine->Busy())
        {
            KeyUsed=Map()==2 && Old>=2550 ? EKeys::LeftMouseButton : EKeys::RightMouseButton;
            Key(KeyUsed,true); Down=true; Next=Now()+1.68;
        }
        Check(E<18,TEXT("smart break timeout ")+Id.ToString());
        return false;
    });
}

static void LiveC()
{
#if WITH_EDITOR
    FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    GroundC();
    BeginSamples();
    if (!Map())
    {
        PunchC();
        Buy(2);
        for (int32 I=1; I<=7; ++I) Hand(FName(*FString::Printf(TEXT("BM.Court.BM_08.%04d"),I)),2);
        Buy(3);
        Hand("BM.Exhibit.BM_13.0001",3,0,true);
        FollowUp();
        Hand("BM.Exhibit.BM_14.0001",3);
        Drive();
        SmartC("BM.South.BM_01.0004",TEXT("02_BM_Live_Excavator_1080p"),-34,8);
        After(.2f,TEXT("pediment"),[](){Check(Progress("BM.South.BM_05.0001").DamageBP==10000,TEXT("pediment chain"));});
    }
    else if (Map()==1)
    {
        EastC();
        Drive();
        SmartC("WH.Residence.WH_01.0003",nullptr,0,0);
        SmartC("WH.Residence.WH_01.0002",TEXT("04_WH_Live_Excavator_1080p"),37,-4);
        After(.2f,TEXT("balcony"),[](){Check(Progress("WH.Residence.WH_03.0001").DamageBP==10000,TEXT("balcony chain"));});
    }
    else
    {
        Hand("FC.Taihe.FC_25.0001",1);
        Hand("FC.Taihe.FC_12.0001",2);
        Drive();
        SmartC("FC.Taihe.FC_01.0025",TEXT("06_FC_Live_Collapse_1080p"),-25,8);
        After(.2f,TEXT("staggered support chain"),[](){
            Event(TEXT("wave"),FString::Printf(TEXT("ticks=%d peak_launches=%d peak_roots=%d pending=%d"),
                Site()->WaveTicks,Site()->PeakLaunches,Site()->PeakRoots,Account()->Supports.Num()));
            Check(Site()->StructuralBreaks==56 && Site()->StructuralGold==9974 && Site()->WaveTicks>1 &&
                Site()->PeakLaunches<=UDemolitionWorldSubsystem::MaxLaunches && Site()->PeakRoots<=UDemolitionWorldSubsystem::MaxRoots &&
                Account()->Supports.IsEmpty(),TEXT("56 paid supports, capped impulses and drained queue"));
        });
    }
    ExitVehicle();
    EndSamples();
    After(.08f,TEXT("live audio before bulk audit"),[](){
        auto* A=PC()->GetWorld()->GetSubsystem<UDemolitionAudioSubsystem>();
        Check(PC()->GetWorld()->GetAudioDeviceRaw() && A->Loaded()==119 && !A->Played.IsEmpty(),TEXT("live audio bank"));
        FString Info=TEXT("bank=119");
        for (const auto& Pair:A->Played) Info+=FString::Printf(TEXT(" %s=%d"),*Pair.Key.ToString(),Pair.Value);
        Event(TEXT("audio"),Info);
    });
    Press(EKeys::Three);
    Press(EKeys::B);
    After(.15f,TEXT("non-default settings before save"),[](){
        PC()->AdjustSetting(50,.4f);
        if (!Account()->bInvertY) PC()->AdjustSetting(51,0);
        PC()->AdjustSetting(52,.88f); PC()->AdjustSetting(53,.94f); PC()->AdjustSetting(54,.76f);
        PC()->AdjustSetting(57,0);
        Check(CVarC(TEXT("r.ScreenPercentage"))==70 && CVarC(TEXT("r.DynamicGlobalIlluminationMethod"))==0,TEXT("fast preset"));
        PC()->AdjustSetting(56,0);
    });
    Press(EKeys::B);
    After(.15f,TEXT("save preset"),[](){ Check(!PC()->bMenu,TEXT("menu closed")); CheckSettingsC(); });
}
