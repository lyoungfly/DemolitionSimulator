// Included only in the developer test translation unit. No capture, controls,
// file IO or camera work is registered until -DemolitionTrailer is requested.
static TUniquePtr<FArchive> FilmFile;
static FDelegateHandle FilmHandle;
static FString Reel;
static int32 Readbacks=0;
static uint64 AskedFrame=0;

static void ReadFilmFrame(int32 Width,int32 Height,const TArray<FColor>& Pixels)
{
    if (!Check(FilmFile && Width==1920 && Height==1080 && Pixels.Num()==Width*Height &&
        GFrameCounter==AskedFrame,TEXT("unexpected trailer readback"))) return;
    FilmFile->Serialize(const_cast<FColor*>(Pixels.GetData()),int64(Pixels.Num())*sizeof(FColor));
    Check(!FilmFile->IsError(),TEXT("write BGRA"));
    FVector Eye; FRotator Look;
    PC()->GetPlayerViewPoint(Eye,Look);
    auto* Excavator=PC()->Driving() ? PC()->Machine.Get() : nullptr;
    UE_LOG(LogTemp,Display,TEXT("DST_FRAME %s %d %llu %.7f %.7f %d %d %lld %d %lld %d %lld %d %.3f %.2f %.2f %.2f %.2f %.2f %.2f %.2f %.2f %s"),
        *Reel,Readbacks,GFrameCounter,Now(),PC()->GetWorld()->GetDeltaSeconds(),Tier(),int(PC()->bMenu),
        Account()->WalletGold,Site()->Combo,Site()->ComboGold,Site()->ChainBreaks,Site()->ChainGold,Site()->AwakeDebris(),
        PC()->Worker->ChargeLevel(),Eye.X,Eye.Y,Eye.Z,Look.Pitch,Look.Yaw,Excavator?Excavator->CabYaw:0.f,
        Excavator?Excavator->BoomPitch:0.f,Excavator?Excavator->Tracks->Speed:0.f,PC()->Focus?*PC()->Focus->StableId.ToString():TEXT("-"));
    ++Readbacks;
}

static bool ReelName(const FString& N)
{
    if (N.IsEmpty() || N.Len()>48) return false;
    for (TCHAR C : N) if (!FChar::IsAlnum(C) && C!='_') return false;
    return true;
}

static void Roll(const FString& Name,int32 N,bool Hud,TFunction<void(int32)> Direct)
{
    Poll(Name,[Name,N,Hud,Direct=MoveTemp(Direct),I=0](float) mutable {
        if (I==0)
        {
            if (!Check(ReelName(Name) && N>0 && N<1801 && !FilmFile,TEXT("take parameters"))) return false;
            Reel=Name;
            Readbacks=0;
            FilmFile.Reset(IFileManager::Get().CreateFileWriter(*(Folder/(Name+TEXT(".bgra")))));
            if (!Check(FilmFile.IsValid(),TEXT("create take"))) return false;
            UE_LOG(LogTemp,Display,TEXT("DST_ROLL %s n=%d hud=%d dt=%.8f"),*Name,N,Hud,PC()->GetWorld()->GetDeltaSeconds());
        }
        if (!Check(Readbacks==I && !FScreenshotRequest::IsScreenshotRequested() &&
            (I==0 || AskedFrame+1==GFrameCounter),TEXT("missing, duplicate or skipped engine frame"))) return false;
        if (I==N)
        {
            const int64 Bytes=FilmFile->Tell();
            const bool Closed=FilmFile->Close();
            FilmFile.Reset();
            UE_LOG(LogTemp,Display,TEXT("DST_CUT %s frames=%d bytes=%lld chain=%d gold=%lld"),*Name,I,Bytes,Site()->StructuralBreaks,Site()->StructuralGold);
            return Check(Closed && Bytes==int64(N)*1920*1080*4,TEXT("take size"));
        }
        Direct(I);
        AskedFrame=GFrameCounter;
        FScreenshotRequest::RequestScreenshot(Folder/TEXT("viewport.png"),Hud,false,false,FIntRect(),true);
        ++I;
        return false;
    });
}

static void Dolly(const TArray<FString>& P,ACameraActor* Camera)
{
    const int32 N=FCString::Atoi(*P[2]);
    auto V=[&](int32 I){return FVector(FCString::Atod(*P[I]),FCString::Atod(*P[I+1]),FCString::Atod(*P[I+2]));};
    const FVector A=V(3),B=V(6),C=V(9),D=V(12);
    const double F0=FCString::Atod(*P[15]),F1=FCString::Atod(*P[16]);
    auto Move=[=](int32 I){
        const double U=double(I)/(N-1);
        const double T=U*.72+U*U*(3-2*U)*.28;
        const auto Eye=FMath::Lerp(A,B,T);
        Camera->SetActorLocationAndRotation(Eye,(FMath::Lerp(C,D,T)-Eye).Rotation());
        Camera->GetCameraComponent()->SetFieldOfView(float(FMath::Lerp(F0,F1,T)));
    };
    After(.035f,P[1],[Move,Camera](){
        Move(0); PC()->SetViewTarget(Camera); PC()->PlayerCameraManager->SetGameCameraCutThisFrame();
    });
    After(3.1f,TEXT("resolve Lumen and TSR"),[](){});
    Roll(P[1],N,false,Move);
    After(.04f,TEXT("return to pawn"),[](){PC()->SetViewTarget(PC()->GetPawn()); PC()->PlayerCameraManager->SetGameCameraCutThisFrame();});
}

// Use the same sweeps and recovery intervals as held inputs, including for
// pre-roll. A shot list contains action times, never HP or money overrides.
static void ShootHand(const TArray<FString>& P)
{
    const FName Id(*P[2]);
    const int32 Level=FCString::Atoi(*P[3]),N=FCString::Atoi(*P[4]);
    const double Distance=FCString::Atod(*P[5]);
    TArray<int32> Strikes;
    for (int32 K=6; K<P.Num(); ++K) Strikes.Add(FCString::Atoi(*P[K]));
    Locate(Id);
    After(.27f,TEXT("compose"),[Id,Level,Distance](){
        PC()->Choose(Level);
        auto* W=PC()->Worker.Get();
        const auto* R=Root(Id);
        const FVector Aim=R->WorkContact;
        const FVector Off=Aim-W->Camera->GetComponentLocation();
        if (Distance<0)
        {
            const FVector To=Aim+FVector(-229,110,0);
            W->AddActorWorldOffset((To-W->GetActorLocation())*FVector(1,1,0),true);
            PC()->SetControlRotation((R->IntactMesh->Bounds.Origin+FVector(0,0,16)-W->Camera->GetComponentLocation()).Rotation());
        }
        else if (Distance>0)
        {
            W->AddActorWorldOffset(-Off.GetSafeNormal2D()*FMath::Max(0.,Distance-Off.Size()),true);
            PC()->SetControlRotation((Aim-W->Camera->GetComponentLocation()).Rotation());
        }
        PC()->PlayerCameraManager->SetGameCameraCutThisFrame();
    });
    After(2.15f,TEXT("settle and focus"),[Id,Level](){
        Check(Tier()==Level,TEXT("tool not owned"));
        UE_LOG(LogTemp,Display,TEXT("DST_AIM %s focus=%s reach=%.2f eye=%s contact=%s"),*Id.ToString(),
            PC()->Focus ? *PC()->Focus->StableId.ToString() : TEXT("-"),PC()->RangeShortfall,
            *PC()->Worker->Camera->GetComponentLocation().ToString(),*Root(Id)->WorkContact.ToString());
    });
    Roll(P[1],N,true,[Id,Strikes,Last=0](int32 I) mutable {
        const auto& ProgressNow=Progress(Id);
        if (Last!=ProgressNow.LostHP)
        {
            Last=ProgressNow.LostHP;
            if (ProgressNow.DamageBP>=6500 && ProgressNow.DamageBP<10000) AimAtPiece(false);
        }
        for (const int32 S : Strikes)
        {
            if (FMath::Abs(S)!=I) continue;
            auto* W=PC()->Worker.Get();
            UE_LOG(LogTemp,Display,TEXT("DST_ACTION %llu %s %d busy=%d"),GFrameCounter,*Reel,S,W->Busy());
            if (S<0) W->Charge(true);
            else W->Strike(false);
        }
    });
    Poll(TEXT("finish pose"),[](float){return !PC()->Worker->Busy();});
}

static void SeatTrailer()
{
    After(.18f,TEXT("ground pad"),[](){Check(PC()->TravelToPad(0),TEXT("ground pad available"));});
    After(.24f,TEXT("call"),[](){PC()->Choose(4);});
    After(.21f,TEXT("seat"),[](){Check(PC()->Machine && PC()->PossessionSwitch(),TEXT("seat available"));});
    After(.54f,TEXT("cab settled"),[](){Check(PC()->Driving(),TEXT("possessed machine"));});
}

static void OrbitTrailer(ACameraActor* Camera,const TArray<FString>& P)
{
    const int32 N=FCString::Atoi(*P[2]);
    const double Begin=FCString::Atod(*P[3]),End=FCString::Atod(*P[4]),Radius=FCString::Atod(*P[5]);
    auto Move=[=](int32 I){
        const double U=double(I)/(N-1),T=U*.7+U*U*(3-2*U)*.3;
        auto* M=PC()->Machine.Get();
        const FVector Center=M->GetActorLocation()+FVector(58,0,0);
        const FVector Eye=Center+FRotator(0,Begin+(End-Begin)*T,0).Vector()*(Radius-105*T)+FVector(0,0,24+185*T);
        const FVector LookAt=Center+FVector(49,0,136+85*T);
        Camera->SetActorLocationAndRotation(Eye,(LookAt-Eye).Rotation());
        Camera->GetCameraComponent()->SetFieldOfView(68.f);
    };
    After(.1f,TEXT("hero setup"),[Move,Camera](){
        PC()->Machine->ToggleManual(); Move(0); PC()->SetViewTarget(Camera);
        PC()->PlayerCameraManager->SetGameCameraCutThisFrame();
    });
    After(2.6f,TEXT("cab warm"),[](){});
    Roll(P[1],N,false,[Move](int32 I){
        Move(I);
        if (I==3) {Key(EKeys::J,true);Key(EKeys::I,true);Key(EKeys::W,true);}
        if (I==20) {Key(EKeys::W,false);Key(EKeys::SpaceBar,true);}
        if (I==28) {Key(EKeys::I,false);Key(EKeys::SpaceBar,false);}
        if (I==36) Key(EKeys::J,false);
        if (I==44) Key(EKeys::U,true);
        if (I==61) Key(EKeys::U,false);
        if (I==75) Key(EKeys::M,true);
        if (I==90) Key(EKeys::M,false);
    });
    After(.04f,TEXT("smart"),[](){
        PC()->Machine->ToggleManual(); PC()->SetViewTarget(PC()->GetPawn()); PC()->PlayerCameraManager->SetGameCameraCutThisFrame();
    });
}

static void ShootBucket(const TArray<FString>& P)
{
    const FName Id(*P[2]);
    const int32 N=FCString::Atoi(*P[3]),Rate=FCString::Atoi(*P[4]);
    const double Yaw=FCString::Atod(*P[5]),Pitch=FCString::Atod(*P[6]);
    After(.04f,TEXT("fixed camera rate"),[Rate](){
        FApp::SetFixedDeltaTime(1./Rate);
        if (PC()->Machine->bWideView) PC()->Machine->ToggleWideView();
    });
    Locate(Id);
    After(.43f,TEXT("bucket target"),[Id](){
        const FVector Adjust=Map()==2 ? FVector(0,174,52) : FVector::ZeroVector;
        PC()->SetControlRotation((Root(Id)->WorkContact-Adjust-PC()->Machine->Arm->GetComponentLocation()).Rotation());
    });
    After(2.1f,TEXT("vehicle prereq"),[Id](){
        UE_LOG(LogTemp,Display,TEXT("DST_AIM %s focus=%s reach=%.2f"),*Id.ToString(),PC()->Focus?*PC()->Focus->StableId.ToString():TEXT("-"),PC()->RangeShortfall);
        Check(PC()->Driving() && !PC()->Machine->bManual && PC()->Focus==Root(Id) && PC()->RangeShortfall<1,TEXT("smart aim before capture"));
    });
    Roll(P[1],N,true,[=,Next=Rate/4,At=-1](int32 I) mutable {
        auto* M=PC()->Machine.Get();
        const auto& Status=Progress(Id);
        if (Status.DamageBP==10000 && At<0)
        {
            At=I; M->ToggleWideView();
            UE_LOG(LogTemp,Display,TEXT("DST_WIDE %s %d"),*Reel,I);
        }
        if (At>=0)
        {
            const double T=FMath::Clamp((I-At)/(Rate*3.5),0.,1.);
            const double Glide=T*T*(3-2*T);
            PC()->SetControlRotation(FRotator(Pitch+Glide*4.,M->GetActorRotation().Yaw+Yaw+(Yaw<0?10:-10)*Glide,0));
            M->TargetLength=2220.f+float(Glide)*325;
        }
        else if (I>=Next && !M->Busy())
        {
            const bool Heavy=Map()!=2 || Status.LostHP<2550;
            UE_LOG(LogTemp,Display,TEXT("DST_BUCKET %llu %d %d"),GFrameCounter,I,Heavy);
            M->Strike(Heavy);
            Next=I+FMath::RoundToInt(1.62*Rate);
        }
    });
    After(.24f,TEXT("support check"),[Id](){
        UE_LOG(LogTemp,Display,TEXT("DST_WAVE %s hp=%d chain=%d gold=%lld pending=%d"),*Id.ToString(),Progress(Id).LostHP,
            Site()->StructuralBreaks,Site()->StructuralGold,Account()->Supports.Num());
        Check(Progress(Id).DamageBP==10000 && (Map()!=2 || (Site()->StructuralBreaks==56 && Account()->Supports.IsEmpty())),TEXT("complete break and wave"));
    });
}

// A re-take on another map can pick up a previously earned, validated ledger.
// Never touch a DS_Career slot and never restore the active level from disk here.
static void FilmCheckpoint(const FString& Name,bool Load)
{
    After(.08f,TEXT("cash continuity"),[Name,Load](){
        if (!Check(ReelName(Name),TEXT("checkpoint name"))) return;
        const FString Path=Folder/(Name+TEXT(".take"));
        TArray<uint8> Bytes;
        auto* State=Account();
        if (Load)
        {
            if (!Check(State->Entries.IsEmpty() && FFileHelper::LoadFileToArray(Bytes,*Path),TEXT("fresh map and take"))) return;
            auto* Prior=Cast<UDemolitionSaveGame>(UGameplayStatics::LoadGameFromMemory(Bytes));
            if (!Check(Prior && Prior->Validate(*PC()->Save->Catalog) && Prior->Supports.IsEmpty(),TEXT("valid past take"))) return;
            for (const auto& Pair:Prior->Entries)
                if (!Check(!Root(Pair.Key),TEXT("foreign contracts only"))) return;
            State->Entries=Prior->Entries;
            State->CommitSeq=Prior->CommitSeq;
            State->WalletGold=Prior->WalletGold;
            State->OwnedMask=Prior->OwnedMask;
            Check(State->Validate(*PC()->Save->Catalog),TEXT("carry over earned equipment"));
        }
        else Check(State->Validate(*PC()->Save->Catalog) && UGameplayStatics::SaveGameToMemory(State,Bytes) &&
                   FFileHelper::SaveArrayToFile(Bytes,*Path),TEXT("export valid earned progress"));
        Event(TEXT("continuity"),Name);
    });
}

static void StartTrailer(UWorld* World)
{
    Controller=Cast<FPC>(World->GetFirstPlayerController());
    if (!Check(PC() && PC()->Worker && PC()->Bank && PC()->Save && PC()->Site &&
        PC()->Save->SlotPrefix.StartsWith(TEXT("DS_Trailer_")) && Account()->Entries.IsEmpty() &&
        World->WorldType==EWorldType::Game && World->GetGameViewport()->ViewModeIndex==VMI_Lit &&
        World->GetGameViewport()->Viewport->GetSizeXY()==FIntPoint(1920,1080) && GDynamicRHI &&
        FString(GDynamicRHI->GetName())==TEXT("D3D12") && World->GetFeatureLevel()==ERHIFeatureLevel::SM6 &&
        CVarC(TEXT("r.ScreenPercentage"))==100 && CVarC(TEXT("r.AntiAliasingMethod"))==4 &&
        CVarC(TEXT("r.DynamicGlobalIlluminationMethod"))==1 && CVarC(TEXT("r.ReflectionMethod"))==1 &&
        CVarC(TEXT("r.Shadow.Virtual.Enable"))==1 && CVarC(TEXT("r.Lumen.DiffuseIndirect.Allow"))==1 &&
        CVarC(TEXT("r.Lumen.Reflections.Allow"))==1,TEXT("isolated native 1080p Lumen SM6"))) return;
    Visit=Account()->CurrentMap;
    if (!Check(World->GetMapName().EndsWith(UDemolitionCatalog::MapName(Map())) && Site()->Roots.Num()==Count[Map()],TEXT("formal map"))) return;
#if WITH_EDITOR
    FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    FApp::SetUseFixedTimeStep(true);
    FApp::SetFixedDeltaTime(1./30);
    Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Trailer/work"));
    IFileManager::Get().MakeDirectory(*Folder,true);
    FString List=Code();
    FParse::Value(FCommandLine::Get(),TEXT("DSTape="),List);
    TArray<FString> Lines;
    if (!Check(ReelName(List) && FFileHelper::LoadFileToStringArray(Lines,*(FPaths::ProjectDir()/TEXT("Trailer/scripts")/(List+TEXT(".txt")))),TEXT("shot list"))) return;
    UE_LOG(LogTemp,Display,TEXT("DST_DEVICE %s %s %s D3D12 SM6 Lumen TSR VSM native=1920x1080 roots=%d slot=%s"),
        *FEngineVersion::Current().ToString(),*GRHIAdapterName,*World->GetMapName(),Site()->Roots.Num(),*PC()->Save->SlotPrefix);
    FilmHandle=UGameViewportClient::OnScreenshotCaptured().AddStatic(&ReadFilmFrame);
    PC()->Bank->OnPayout.AddLambda([](FName Id,int64 Delta){
        auto* R=Root(Id);
        UE_LOG(LogTemp,Display,TEXT("DST_PAY %llu %s %s %lld %d %d %lld %d"),GFrameCounter,*Id.ToString(),R?*R->Spec.Profile.ToString():TEXT("-"),
            Delta,Progress(Id).LostHP,Progress(Id).DamageBP,Account()->WalletGold,Site()->Combo);
    });
    auto* Camera=World->SpawnActor<ACameraActor>();
    Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
    CheckLiftC(false,false,TEXT("trailer ground"));
    for (FString Line:Lines)
    {
        Line.TrimStartAndEndInline();
        if (Line.IsEmpty() || Line.StartsWith(TEXT("#"))) continue;
        TArray<FString> P;
        Line.ParseIntoArrayWS(P);
        auto Num=[&](int32 I){return FCString::Atoi(*P[I]);};
        if (P.Num()==17 && P[0]=="fly") Dolly(P,Camera);
        else if (P.Num()>=7 && P[0]=="hand") ShootHand(P);
        else if (P.Num()==3 && P[0]=="earn") Hand(FName(*P[1]),Num(2));
        else if (P.Num()==2 && P[0]=="buy") Buy(Num(1));
        else if (P.Num()==2 && (P[0]=="store" || P[0]=="carry")) FilmCheckpoint(P[1],P[0]=="carry");
        else if (P[0]=="shop")
        {
            Roll(TEXT("shop"),32,true,[](int32 I){
                if (I==1) PC()->ToggleMenu();
                if (I==21) PC()->MenuAction(2);
            });
            After(.13f,TEXT("wood purchase"),[](){Check(Tier()==2 && !PC()->bMenu,TEXT("shop purchase"));});
        }
        else if (P[0]=="seat") SeatTrailer();
        else if (P.Num()==6 && P[0]=="orbit") OrbitTrailer(Camera,P);
        else if (P.Num()==7 && P[0]=="bucket") ShootBucket(P);
        else if (P.Num()==2 && P[0]=="wait") After(float(FCString::Atod(*P[1])),TEXT("settle"),[](){});
        else if (!Check(false,TEXT("bad take: ")+Line)) return;
    }
    After(.26f,TEXT("wrap"),[](){
        UGameViewportClient::OnScreenshotCaptured().Remove(FilmHandle);
        if (!Check(Account()->Validate(*PC()->Save->Catalog),TEXT("final ledger"))) return;
        Leaving=true;
        UE_LOG(LogTemp,Display,TEXT("DST_PASS %s"),*Code());
        FPlatformMisc::RequestExitWithStatus(false,0);
    });
    Tick();
}
