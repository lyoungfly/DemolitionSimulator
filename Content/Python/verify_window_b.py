"""Run in the standard GUI editor only. Finish normally via -ExecutePythonScript."""
import unreal as ue
from landmark_common import check, get
w=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
check(w and w.get_path_name().startswith('/Game/Demolition/Maps/L_BritishMuseum.'),str(w))
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
check(sum(isinstance(a,ue.DestructibleAssetActor) for a in actors)==308,'editor roots')
check(any('DS_Surround' in map(str,get(a,'tags')) for a in actors),'editor site')
ue.log('DSB_EDITOR_READY '+w.get_path_name())
ue.EditorPythonScripting.set_keep_python_script_alive(True)
elapsed=0.
def tick(delta):
    global elapsed
    elapsed+=min(.1,delta)
    if elapsed<5:return
    lang=ue.InternationalizationLibrary.get_current_language()
    ue.log('DSB_EDITOR_LANGUAGE '+lang+' locale='+ue.InternationalizationLibrary.get_current_locale())
    ue.unregister_slate_post_tick_callback(handle)
    ue.log('DSB_EDITOR_WINDOW_PASS')
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
handle=ue.register_slate_post_tick_callback(tick)
