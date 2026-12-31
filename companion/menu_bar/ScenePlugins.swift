import AppKit
final class PluginRangeBox:NSView {
 let slider:NSSlider,label:NSTextField,title:String,step:Int,onChange:(Int)->Void
 init(title:String,value:Int,min:Int,max:Int,step:Int,onChange:@escaping(Int)->Void){
  self.title=title;self.step=step;self.onChange=onChange
  slider=NSSlider(value:Double(value),minValue:Double(min),maxValue:Double(max),target:nil,action:nil)
  label=NSTextField(labelWithString:"\(title) · \(value)")
  super.init(frame:NSRect(x:0,y:0,width:250,height:58));label.frame=NSRect(x:15,y:32,width:220,height:20)
  slider.frame=NSRect(x:15,y:5,width:220,height:24);slider.isContinuous=false;slider.target=self;slider.action=#selector(changed(_:));addSubview(label);addSubview(slider)
 }
 required init?(coder:NSCoder){fatalError()}
 @objc func changed(_ sender:NSSlider){let steps=(Int(sender.maxValue)-Int(sender.minValue))/step;let index=max(0,min(steps,Int(((sender.doubleValue-sender.minValue)/Double(step)).rounded())));let value=Int(sender.minValue)+index*step;label.stringValue="\(title) · \(value)";onChange(value)}
}
struct SceneInclusionRow {let id:String,title:String,included:Bool}
final class SceneInclusionChecklist:NSView {
 private var lastSelection:[String:Bool]?
 var buttons:[NSButton]=[];let all=NSButton(),onToggle:(String)->Void,onDone:()->Void
 override var isFlipped:Bool{true}
 init(rows:[SceneInclusionRow],onToggle:@escaping(String)->Void,onDone:@escaping()->Void){
  self.onToggle=onToggle;self.onDone=onDone
  super.init(frame:NSRect(x:0,y:0,width:275,height:CGFloat(rows.count*25+86)))
  all.setButtonType(.switch);all.title="All";all.allowsMixedState=true;all.target=self;all.action=#selector(toggle(_:));all.identifier=NSUserInterfaceItemIdentifier("*");all.frame=NSRect(x:14,y:6,width:245,height:24);addSubview(all)
  for (i,row) in rows.enumerated(){let b=NSButton(checkboxWithTitle:row.title,target:self,action:#selector(toggle(_:)));b.identifier=NSUserInterfaceItemIdentifier(row.id);b.frame=NSRect(x:14,y:CGFloat(39+i*25),width:245,height:24);buttons.append(b);addSubview(b)}
  let done=NSButton(title:"Done",target:self,action:#selector(finish(_:)));done.frame=NSRect(x:190,y:CGFloat(rows.count*25+48),width:70,height:28);addSubview(done);update(rows)
 }
 required init?(coder:NSCoder){fatalError()}
 func update(_ rows:[SceneInclusionRow]){let selected=Dictionary(uniqueKeysWithValues:rows.map{($0.id,$0.included)});if selected==lastSelection{return};lastSelection=selected;all.state=rows.allSatisfy{$0.included} ? .on:rows.contains{$0.included} ? .mixed:.off;for b in buttons{b.state=selected[b.identifier!.rawValue]==true ? .on:.off}}
 @objc func toggle(_ button:NSButton){onToggle(button.identifier!.rawValue)}
 @objc func finish(_ button:NSButton){onDone()}
}
extension AppDelegate {
 func applySceneCatalog(){
  guard pluginCatalog["version"] as? Int==1 else{return}
  let count=hardware["scene_count"] as? Int
  scenes=folderScenes.filter{$0["renderer"] as? String=="native"}.compactMap{v -> Scene? in
   guard let id=v["native_id"] as? Int,let name=v["name"] as? String,count==nil || id<2+count! else{return nil};return Scene(id:id,name:name)
  }.sorted{$0.id<$1.id}
 }
 var localFolderScenes:[[String:Any]]{folderScenes.filter{$0["renderer"] as? String=="local"}}
 var currentFolderID:String?{(64..<96).contains(currentScene) ? libraryState["active_id"] as? String:pluginSettings["active"] as? String}
 var localFolderIncluded:[String:Bool]{pluginSettings["included"] as? [String:Bool] ?? [:]}
 var anyCarouselScenes:Bool{prefs.enabledMask != 0 || localFolderScenes.contains{localFolderIncluded[$0["id"] as? String ?? ""] == true}}
 var folderScenes:[[String:Any]]{pluginCatalog["scenes"] as? [[String:Any]] ?? []}
 func addFolderScenes(to picker:NSMenu){
  picker.addItem(.separator());add("Open Scenes Folder…",to:picker,action:#selector(openScenesFolder(_:)))
  guard !folderScenes.isEmpty else{return}
  add("Folder Scenes",to:picker,enabled:false)
  for scene in folderScenes where scene["renderer"] as? String != "native"{
   guard let id=scene["id"] as? String,let name=scene["name"] as? String else{continue}
   let entry=add(name,to:picker,checked:currentFolderID==id && (currentScene==250 || (64..<96).contains(currentScene)))
   let options=NSMenu();options.autoenablesItems=false;entry.submenu=options
   let show=add("Show \(name)",to:options,action:#selector(showFolderScene(_:)),enabled:connected && hardware[scene["renderer"] as? String=="local" ? "local_scenes":"host_scenes"] as? Bool==true)
   show.representedObject=["id":id,"device":selectedDeviceId,"epoch":selectionEpoch]
   if scene["renderer"] as? String=="mac"{add("Rendered by Mac",to:options,enabled:false)}
   if hardware[scene["renderer"] as? String=="local" ? "local_scenes":"host_scenes"] as? Bool != true{add("One-time firmware update needed",to:options,enabled:false)}
   let saved=(pluginSettings["options"] as? [String:[String:Any]])?[id] ?? [:]
   for o in scene["options"] as? [[String:Any]] ?? []{
    guard let key=o["id"] as? String,let title=o["label"] as? String,let type=o["type"] as? String else{continue}
    let value=saved[key] ?? o["default"] as Any
    if type=="range",let lo=o["min"] as? Int,let hi=o["max"] as? Int,let step=o["step"] as? Int,let current=value as? Int{
     let device=selectedDeviceId,epoch=selectionEpoch
     let view=PluginRangeBox(title:title,value:current,min:lo,max:hi,step:step){[weak self] value in self?.saveFolderOption(id,key:key,value:value,device:device,epoch:epoch)}
     let item=NSMenuItem();item.view=view;options.addItem(item)
    }else if type=="bool"{
     let item=add(title,to:options,action:#selector(folderOption(_:)),checked:value as? Bool ?? false)
     item.representedObject=["id":id,"key":key,"value": !(value as? Bool ?? false),"device":selectedDeviceId,"epoch":selectionEpoch] as [String:Any]
    }else if type=="choice"{
     let choices=NSMenu();choices.autoenablesItems=false;add(title,to:options).submenu=choices
     for choice in o["choices"] as? [String] ?? []{
      let item=add(choice,to:choices,action:#selector(folderOption(_:)),checked:value as? String==choice)
      item.representedObject=["id":id,"key":key,"value":choice,"device":selectedDeviceId,"epoch":selectionEpoch]
     }
    }
   }
  }
 }
 @objc func openScenesFolder(_ sender:NSMenuItem){NSWorkspace.shared.open(dataRoot.appendingPathComponent("scenes"))}
 @objc func showFolderScene(_ sender:NSMenuItem){
  guard connected,let v=sender.representedObject as? [String:String],v["device"]==selectedDeviceId,v["epoch"]==selectionEpoch else{return}
  guard let scene=folderScenes.first(where:{$0["id"] as? String==v["id"]}),hardware[scene["renderer"] as? String=="local" ? "local_scenes":"host_scenes"] as? Bool==true else{return}
  var settings=pluginSettings;settings["device_id"]=selectedDeviceId;settings["active"]=v["id"];settings["token"]=UUID().uuidString
  do{try writePrivate(settings,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=settings}catch{showError(error.localizedDescription)}
 }
 @objc func folderOption(_ sender:NSMenuItem){
  guard let v=sender.representedObject as? [String:Any],let id=v["id"] as? String,let key=v["key"] as? String,let value=v["value"],let device=v["device"] as? String,let epoch=v["epoch"] as? String else{return}
  saveFolderOption(id,key:key,value:value,device:device,epoch:epoch)
 }
 func saveFolderOption(_ id:String,key:String,value:Any,device:String,epoch:String){
  guard device==selectedDeviceId,epoch==selectionEpoch else{return}
  var settings=pluginSettings;var options=settings["options"] as? [String:[String:Any]] ?? [:];var item=options[id] ?? [:];item[key]=value;options[id]=item;settings["options"]=options;settings["device_id"]=device
  settings["revision"]=UUID().uuidString
  if settings["active"] as? String==id{settings["token"]=UUID().uuidString}
  do{try writePrivate(settings,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=settings}catch{showError(error.localizedDescription)}
 }
 func inclusionRows()->[SceneInclusionRow]{
  scenes.map{SceneInclusionRow(id:"native:\($0.id)",title:$0.name,included:prefs.enabledMask & (1 << ($0.id-2)) != 0)}+localFolderScenes.compactMap{v in guard let id=v["id"] as? String,let name=v["name"] as? String else{return nil};return SceneInclusionRow(id:id,title:name,included:localFolderIncluded[id] ?? false)}
 }
 func toggleSceneInclusion(_ id:String){
  load();var included=localFolderIncluded
  if id=="*"{let enable = !inclusionRows().allSatisfy{$0.included};prefs.enabledMask=enable ? scenes.reduce(0){$0 | (1 << ($1.id-2))}:0;for scene in localFolderScenes{if let key=scene["id"] as? String{included[key]=enable}};save()}
  else if id.hasPrefix("native:"),let number=Int(id.dropFirst(7)),scenes.contains(where:{$0.id==number}){prefs.enabledMask ^= 1 << (number-2);save()}
  else if localFolderScenes.contains(where:{$0["id"] as? String==id}){included[id] = !(included[id] ?? false)}else{return}
  var settings=pluginSettings;settings["included"]=included;settings["device_id"]=selectedDeviceId;settings["revision"]=UUID().uuidString
  do{try writePrivate(settings,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=settings;folderInclusionChecklist?.update(inclusionRows())}catch{showError(error.localizedDescription)}
 }
 func folderProfile()->FolderProfile?{
  let included=localFolderIncluded.filter{$0.value};let raw=pluginSettings["options"] as? [String:[String:Any]] ?? [:]
  var options:[String:[String:SceneOption]]=[:]
  for (id,items) in raw{var values:[String:SceneOption]=[:];for (key,v) in items{if let value=SceneOption(v){values[key]=value}};if !values.isEmpty{options[id]=values}}
  let active=currentFolderID
  return included.isEmpty && options.isEmpty && active==nil ? nil:FolderProfile(included:included,options:options,active:active)
 }
 func applyFolderProfile(_ profile:FolderProfile?){
  var value=pluginSettings;value["device_id"]=selectedDeviceId;value["included"]=profile?.included ?? [:];value["active"]=profile?.active
  if let options=profile?.options{value["options"]=options.mapValues{$0.mapValues{$0.foundation}}}
  value["token"]=UUID().uuidString;value["revision"]=UUID().uuidString
  do{try writePrivate(value,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=value}catch{showError(error.localizedDescription)}
 }
 func clearFolderScene(){
  guard pluginSettings["active"] as? String != nil else{return}
  var v=pluginSettings;v.removeValue(forKey:"active");v["token"]=UUID().uuidString
  try? writePrivate(v,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=v
 }
}
