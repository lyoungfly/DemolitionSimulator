#include "DemolitionEditorLibrary.h"
#include "DemolitionExcavatorPawn.h"
#include "DestructibleAssetActor.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "PhysicsEngine/BodySetup.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "StaticMeshCompiler.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/PointLightComponent.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"

namespace
{
    template<class T>
    T* Fixture(UWorld* W,FString Name,FVector Location,FRotator Rotation=FRotator::ZeroRotator)
    {
        auto* A = W->SpawnActor<T>(Location,Rotation);
        if (A)
        {
            A->SetActorLabel(Name);
            A->Tags.Add("DS_Formal");
            A->MarkPackageDirty();
        }
        return A;
    }
}

AActor* UDemolitionEditorLibrary::PlantSite(UWorld* World,FName Id,UStaticMesh* Mesh,const TArray<FTransform>& Transforms,bool bGround)
{
    if (!World || World->WorldType!=EWorldType::Editor || !Mesh || Transforms.IsEmpty()) return nullptr;
    auto* Owner=World->SpawnActor<AActor>();
    if (!Owner) return nullptr;
    Owner->SetActorLabel(Id.ToString());
    Owner->Tags.Add("DS_Surround");
    auto* Group=NewObject<UHierarchicalInstancedStaticMeshComponent>(Owner,Id,RF_Transactional);
    Owner->AddInstanceComponent(Group);
    Owner->SetRootComponent(Group);
    Group->SetMobility(EComponentMobility::Static);
    Group->SetStaticMesh(Mesh);
    // Kilometre-scale terrain can receive shade, but should not invalidate
    // every VSM page or dominate the distance field used by the museum.
    if (bGround || Id.ToString().EndsWith(TEXT("Horizon")))
    {
        Group->SetCastShadow(false);
        Group->SetAffectDistanceFieldLighting(false);
    }
    Group->SetCollisionProfileName(TEXT("BlockAll"));
    Group->SetCollisionEnabled(bGround ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    Group->SetCollisionResponseToChannel(DemolitionTrace,ECR_Ignore);
    Group->RegisterComponent();
    Group->AddInstances(Transforms,false,true,false);
    Group->BuildTreeIfOutdated(false,true);
    Owner->MarkPackageDirty();
    return Group->GetInstanceCount()==Transforms.Num() ? Owner : nullptr;
}

bool UDemolitionEditorLibrary::ReadyCollision(UWorld* World)
{
    if (!World || !World->GetPhysicsScene()) return false;
    FStaticMeshCompilingManager::Get().FinishAllCompilation();
    World->GetPhysicsScene()->ProcessDeferredCreatePhysicsState();
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        UStaticMeshComponent* C = nullptr;
        if (auto* S = Cast<AStaticMeshActor>(*It)) C=S->GetStaticMeshComponent();
        else if (auto* R = Cast<ADestructibleAssetActor>(*It)) C=R->IntactMesh;
        if (!C || !C->GetStaticMesh() || !C->IsCollisionEnabled()) continue;
        if (!C->IsPhysicsStateCreated()) C->RecreatePhysicsState();
        if (!C->GetBodyInstance() || !C->GetBodyInstance()->IsValidBodyInstance()) return false;
    }
    return true;
}

bool UDemolitionEditorLibrary::AddDaylight(UWorld* World,const TArray<FVector>& FillPositions)
{
    if (!World || World->WorldType!=EWorldType::Editor || FillPositions.IsEmpty()) return false;
    auto* Air = Fixture<ASkyAtmosphere>(World,TEXT("Daylight_Atmosphere"),FVector::ZeroVector);
    auto* Sun = Fixture<ADirectionalLight>(World,TEXT("Daylight_Sun"),FVector(0,0,5500),FRotator(-34,39,0));
    auto* Sky = Fixture<ASkyLight>(World,TEXT("Daylight_Sky"),FVector(0,0,3000));
    auto* Fog = Fixture<AExponentialHeightFog>(World,TEXT("Daylight_Haze"),FVector(0,0,-180));
    auto* Cloud = Fixture<AVolumetricCloud>(World,TEXT("Daylight_Clouds"),FVector(0,0,1250));
    if (!Sun || !Sky || !Fog || !Air || !Cloud) return false;
    auto* Direct = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
    Direct->SetMobility(EComponentMobility::Movable);
    Direct->SetWorldRotation(FRotator(-34,39,0));
    Direct->SetAtmosphereSunLight(true);
    Direct->SetForwardShadingPriority(2);
    Direct->SetLightColor(FLinearColor(1.f,.914f,.784f));
    Direct->SetIntensity(3.45f);
    Direct->SetDynamicShadowDistanceMovableLight(15500);
    Direct->SetDynamicShadowCascades(4);
    auto* Ambient = Sky->GetLightComponent();
    Ambient->SetMobility(EComponentMobility::Movable);
    Ambient->SetLowerHemisphereColor(FLinearColor(.13f,.145f,.18f));
    Ambient->SetIntensity(1.17f);
    Ambient->SetRealTimeCaptureEnabled(true);
    Fog->GetComponent()->SetFogDensity(.009f);
    Fog->GetComponent()->SetStartDistance(2600.f);
    Fog->GetComponent()->SetFogMaxOpacity(.36f);
    UMaterialInterface* Clouds = LoadObject<UMaterialInterface>(nullptr,
        TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"));
    if (!Clouds) return false;
    Cloud->FindComponentByClass<UVolumetricCloudComponent>()->SetMaterial(Clouds);
    int32 N=0;
    for (const FVector& Pos : FillPositions)
    {
        auto* Lamp = Fixture<APointLight>(World,FString::Printf(TEXT("Gallery_Fill_%02d"),++N),Pos);
        if (!Lamp) return false;
        auto* Point = CastChecked<UPointLightComponent>(Lamp->GetLightComponent());
        Point->SetMobility(EComponentMobility::Movable);
        Point->SetCastShadows(false);
        Point->SetLightColor(N%3==0 ? FLinearColor(.78f,.88f,1.f) : FLinearColor(1.f,.86f,.66f));
        Point->SetIntensityUnits(ELightUnits::Candelas);
        // Portico lamps have short throws. Preserve detail in pale stone and lacquer.
        const bool Porch = Pos.X < 5000 && (Pos.Z < 1000 || Pos.X < -1500);
        Point->SetIntensity(Porch ? 3.2f : 24.f);
        Point->SetSourceRadius(62.f);
        Point->SetAttenuationRadius(1380.f);
    }
    return VerifyDaylight(World,N);
}

bool UDemolitionEditorLibrary::VerifyDaylight(UWorld* World,int32 ExpectedFills)
{
    if (!World) return false;
    int32 Lights=0, Sun=0, Sky=0, Fog=0, Air=0, Cloud=0;
    for (TActorIterator<AActor> It(World); It; ++It)
    {
        if (auto* A = Cast<APointLight>(*It)) Lights += A->GetLightComponent()->Intensity>0;
        if (auto* A = Cast<ADirectionalLight>(*It)) Sun += A->GetLightComponent()->Intensity>0;
        if (auto* A = Cast<ASkyLight>(*It)) Sky += A->GetLightComponent()->Intensity>0;
        if (auto* A = Cast<AExponentialHeightFog>(*It)) Fog += A->GetComponent()->FogDensity>0;
        if (It->IsA<ASkyAtmosphere>()) ++Air;
        if (It->IsA<AVolumetricCloud>()) ++Cloud;
    }
    return Lights==ExpectedFills && Lights>0 && Sun==1 && Sky==1 && Fog==1 && Air==1 && Cloud==1;
}

namespace
{
    bool Fits(UWorld* W,const FVector& Ground,const FQuat& Q,bool Vehicle,const FCollisionQueryParams& Query)
    {
        if (!Vehicle) return !W->OverlapBlockingTestByChannel(Ground+FVector(0,0,93),Q,ECC_Pawn,
                                                              FCollisionShape::MakeCapsule(36,90),Query);
        if (W->OverlapBlockingTestByChannel(Ground+FVector(0,0,56),Q,ECC_Pawn,
                                              FCollisionShape::MakeBox(ADemolitionExcavatorPawn::Extents()),Query)) return false;
        return !W->OverlapBlockingTestByChannel(Ground+FVector(0,0,211),Q,ECC_Pawn,
                                                 FCollisionShape::MakeBox(FVector(143,117,104)),Query);
    }

    // The reset pose's heavy swing, sampled along the same joint curves as Tick.
    // Work coordinates are centimetres at the underside of the tracks.
    FVector Tooth(double Phase)
    {
        const double Wind = FMath::SmoothStep(0.,.24,Phase);
        const double Hit = FMath::SmoothStep(.24,.72,Phase);
        const double A = 33+25*(Wind-Hit)-18*Hit;
        const double B = A-103+26*(Wind-Hit)+27*Hit;
        const double C = B-40+20*(Wind-Hit)+18*Hit;
        return FVector(61,0,174.7)+FRotator(A,0,0).Vector()*380+FRotator(B,0,0).Vector()*265+FRotator(C,0,0).Vector()*105;
    }

    bool StrikeSample(ADestructibleAssetActor* R,const FTransform& T,const FCollisionQueryParams& Query,FVector& Contact,bool Crouched)
    {
        const bool Vehicle = R->Spec.MinTier==4;
        UWorld* W = R->GetWorld();
        const FVector Base = T.GetLocation();
        const FRotator Facing(0,T.Rotator().Yaw,0);
        const auto Q = Facing.Quaternion();
        if (!Fits(W,Base,Q,Vehicle,Query)) return false;
        auto Sweep = [&](const FVector& From,const FVector& To)
        {
            FHitResult Hit;
            if (!W->SweepSingleByChannel(Hit,From,To,FQuat::Identity,DemolitionTrace,
                    FCollisionShape::MakeSphere(Vehicle ? 36.f : 18.f),Query) || Hit.GetActor()!=R) return false;
            Contact = Hit.ImpactPoint;
            return true;
        };
        if (!Vehicle)
        {
            const FVector Eye = Base + FVector(0,0,Crouched ? 82 : 165) + Facing.Vector()*2;
            const FVector Dir = T.GetRotation().GetForwardVector();
            return Sweep(Eye+Dir*8,Eye+Dir*(UDemolitionCatalog::Tool(R->Spec.MinTier).ReachCm-18));
        }
        for (double Lateral : {0.,-51.,51.})
        {
            auto At = [&](double P){ return Base + Q.RotateVector(Tooth(P)+FVector(0,Lateral,0)); };
            FVector From = At(.21);
            for (int32 J=1; J<=32; ++J)
            {
                const FVector To = At(.21+J*.016);
                if (Sweep(From,To)) return true;
                From = To;
            }
        }
        return false;
    }

    bool Landing(UWorld* W,const FVector& Ground,const FQuat& Q,bool Vehicle,const FCollisionQueryParams& Query)
    {
        FHitResult Hit;
        return W->LineTraceSingleByChannel(Hit,Ground+FVector(0,0,56),Ground-FVector(0,0,14),ECC_WorldStatic,Query) &&
            Hit.ImpactNormal.Z >= .8 && FMath::Abs(Hit.ImpactPoint.Z-Ground.Z)<3.5 && Fits(W,Ground,Q,Vehicle,Query);
    }
}

bool UDemolitionEditorLibrary::ValidateLanding(UWorld* World,const FTransform& Ground,bool bVehicle)
{
    if (!World) return false;
    const FCollisionQueryParams Q(SCENE_QUERY_STAT(DemolitionLanding),false);
    const auto P = Ground.GetLocation();
    if (Landing(World,P,Ground.GetRotation(),bVehicle,Q)) return true;
    FHitResult Hit;
    World->LineTraceSingleByChannel(Hit,P+FVector(0,0,56),P-FVector(0,0,170),ECC_WorldStatic,Q);
    UE_LOG(LogTemp,Display,TEXT("DS_UNSAFE %s hit=%s z=%.2f normal=%.2f fits=%d"),*P.ToString(),
        *GetNameSafe(Hit.GetActor()),Hit.ImpactPoint.Z,Hit.ImpactNormal.Z,Fits(World,P,Ground.GetRotation(),bVehicle,Q));
    for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
    {
        auto* C = It->GetStaticMeshComponent();
        if (!C->GetStaticMesh() || !C->Bounds.GetBox().ExpandBy(10.).IsInside(P)) continue;
        UStaticMesh* M = C->GetStaticMesh();
        auto* B = M->GetBodySetup();
        const bool Valid = C->LineTraceComponent(Hit,P+FVector(0,0,100),P-FVector(0,0,200),Q);
        UE_LOG(LogTemp,Display,TEXT("DS_SURFACE %s physics=%d body=%d collisionData=%d tri=%d skip=%d localRay=%d"),
            *M->GetName(),C->IsPhysicsStateCreated(),C->GetBodyInstance() && C->GetBodyInstance()->IsValidBodyInstance(),
            M->ContainsPhysicsTriMeshData(false),B->TriMeshGeometries.Num(),B->bNeverNeedsCookedCollisionData,Valid);
    }
    return false;
}

bool UDemolitionEditorLibrary::FindWorkPosition(ADestructibleAssetActor* Root,UStaticMesh* Deck,FVector Aim,FVector Preferred,
    const TArray<ADestructibleAssetActor*>& Removable)
{
    if (!Root || !Deck || !Root->IntactMesh || !Root->IntactMesh->GetStaticMesh()) return false;
    UWorld* W = Root->GetWorld();
    if (!W || W->WorldType!=EWorldType::Editor) return false;
    const bool Vehicle = Root->Spec.MinTier==4;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(DemolitionAccess),false);
    for (const auto* Other : Removable) if (Other && Other!=Root) Query.AddIgnoredActor(Other);
    Root->Modify();
    Root->bHasAccess = false;
    Root->AccessBlockers.Reset();
    Root->WorkDeck=Deck;
    const float Reach = UDemolitionCatalog::Tool(Root->Spec.MinTier).ReachCm;
    // Try the exchange marker first. The exporter specified a nominal radius,
    // so the chassis can be offset to match the real three-tooth trajectory.
    auto Candidate = [&](FVector Base,const FVector& Point,bool TryFloor)
    {
        FHitResult Floor;
        bool NeedsDeck=true;
        if (TryFloor && W->LineTraceSingleByChannel(Floor,Base+FVector(0,0,Vehicle ? 155. : 142.),
            Base-FVector(0,0,Vehicle ? 148. : 100.),ECC_WorldStatic,Query) &&
            Floor.ImpactNormal.Z>=.82 && !Cast<ADestructibleAssetActor>(Floor.GetActor()))
        {
            Base.Z=Floor.ImpactPoint.Z;
            NeedsDeck=false;
        }
        if (NeedsDeck && Base.Z<0) return false;
        const FRotator Yaw(0,(Point-Base).Rotation().Yaw,0);
        const bool Crouch = !Vehicle && Point.Z-Base.Z<112 && Root->Spec.MinTier<=2;
        const FVector Eye = Base+FVector(0,0,Crouch ? 82 : 165);
        FRotator View = Vehicle ? Yaw : (Point-(Eye+Yaw.Vector()*2)).Rotation();
        if (FMath::Abs(View.Pitch)>81) return false;
        if (!Vehicle && FVector::Dist(Point,Eye)>Reach+4) return false;
        if (NeedsDeck && W->OverlapBlockingTestByChannel(Base-FVector(0,0,Vehicle ? 12. : 5.),Yaw.Quaternion(),ECC_Pawn,
            FCollisionShape::MakeBox(Vehicle ? FVector(259,258,11) : FVector(53,53,4)),Query)) return false;
        FVector Contact;
        const FTransform T(View,Base);
        if (!StrikeSample(Root,T,Query,Contact,Crouch)) return false;
        Root->bCrouchAccess=Crouch;
        Root->WorkPosition=T;
        Root->WorkContact=Contact;
        Root->bNeedsDeck=NeedsDeck;
        Root->bHasAccess=true;
        for (auto* Other : Removable)
        {
            if (!Other || Other==Root) continue;
            const double Radius = Vehicle ? 860 : 410;
            if (Other->IntactMesh->Bounds.GetBox().ComputeSquaredDistanceToPoint(Base) < Radius*Radius)
                Root->AccessBlockers.AddUnique(Other);
        }
        Root->MarkPackageDirty();
        return true;
    };
    if (Vehicle && Candidate(Preferred,Aim,true)) return true;
    const auto* Desc = Root->IntactMesh->GetStaticMesh()->GetMeshDescription(0);
    if (!Desc || Desc->Triangles().Num()<1) return false;
    const auto Pos = FStaticMeshConstAttributes(*Desc).GetVertexPositions();
    const auto Pose = Root->IntactMesh->GetComponentTransform();
    const double Initial = (Preferred-Aim).GetSafeNormal2D().Rotation().Yaw;
    const int32 Count = Desc->Triangles().Num();
    const int32 Limit = FMath::Min(Count,Vehicle ? 52 : 96);
    for (int32 I=-1; I<Limit; ++I)
    {
        FVector Target=Aim;
        if (I>=0)
        {
            const FTriangleID Triangle((I*int64(Count)+Count/2)/Limit);
            const auto Vertices = Desc->GetTriangleVertices(Triangle);
            Target = Pose.TransformPosition(FVector(Pos[Vertices[0]]+Pos[Vertices[1]]+Pos[Vertices[2]])/3.);
        }
        for (int32 D=0; D<12; ++D)
        {
            const FVector Dir = FRotator(0,Initial + D*150,0).Vector();
            if (Vehicle)
            {
                for (double Z : {188.,53.,305.,-31.})
                {
                    FVector Base = Target+Dir*(Z < 0 ? 581. : 615.)-FVector(0,0,Z);
                    Base.Z=FMath::Max(0.,Base.Z);
                    if (Candidate(Base,Target,true) || Candidate(Base,Target,false)) return true;
                }
            }
            else
            {
                for (double Dist : {.68*Reach, .43*Reach, .9*Reach})
                {
                    const FVector Base = Target+Dir*Dist-FVector(0,0,165);
                    if (Candidate(Base,Target,true) || Candidate(Base,Target,false) ||
                        Candidate(Base+FVector(0,0,.61*Reach),Target,false) ||
                        Candidate(Base-FVector(0,0,.61*Reach),Target,false)) return true;
                }
            }
        }
    }
    return false;
}

bool UDemolitionEditorLibrary::VerifyWorkPosition(ADestructibleAssetActor* Root)
{
    if (!Root || !Root->bHasAccess || !Root->WorkDeck.LoadSynchronous()) return false;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ReplayAccess),false);
    for (ADestructibleAssetActor* Other : Root->AccessBlockers)
    {
        if (!Other || Other==Root || Other->GetWorld()!=Root->GetWorld()) return false;
        Query.AddIgnoredActor(Other);
    }
    FVector Contact;
    const auto& T = Root->WorkPosition;
    const FQuat Q = FRotator(0,T.Rotator().Yaw,0).Quaternion();
    const bool Vehicle = Root->Spec.MinTier==4;
    if (Root->bNeedsDeck)
    {
        if (Root->GetWorld()->OverlapBlockingTestByChannel(T.GetLocation()-FVector(0,0,Vehicle ? 12. : 5.),Q,ECC_Pawn,
            FCollisionShape::MakeBox(Vehicle ? FVector(259,258,11) : FVector(53,53,4)),Query)) return false;
    }
    else if (!Landing(Root->GetWorld(),T.GetLocation(),Q,Vehicle,Query)) return false;
    return StrikeSample(Root,T,Query,Contact,Root->bCrouchAccess);
}

