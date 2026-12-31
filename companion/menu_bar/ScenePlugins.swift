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
extension AppDelegate {
 var folderScenes:[[String:Any]]{pluginCatalog["scenes"] as? [[String:Any]] ?? []}
 func addFolderScenes(to picker:NSMenu){
  picker.addItem(.separator());add("Open Scenes Folder…",to:picker,action:#selector(openScenesFolder(_:)))
  guard !folderScenes.isEmpty else{return}
  add("Folder Scenes",to:picker,enabled:false)
  for scene in folderScenes{
   guard let id=scene["id"] as? String,let name=scene["name"] as? String else{continue}
   let entry=add(name,to:picker,checked:pluginSettings["active"] as? String==id && device["scene"] as? Int==250)
   let options=NSMenu();options.autoenablesItems=false;entry.submenu=options
   let show=add("Show \(name)",to:options,action:#selector(showFolderScene(_:)),enabled:connected && hardware["host_scenes"] as? Bool==true)
   show.representedObject=["id":id,"device":selectedDeviceId,"epoch":selectionEpoch]
   if hardware["host_scenes"] as? Bool != true{add("One-time firmware update needed",to:options,enabled:false)}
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
  guard connected,hardware["host_scenes"] as? Bool==true,let v=sender.representedObject as? [String:String],v["device"]==selectedDeviceId,v["epoch"]==selectionEpoch else{return}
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
  if settings["active"] as? String==id{settings["token"]=UUID().uuidString}
  do{try writePrivate(settings,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=settings}catch{showError(error.localizedDescription)}
 }
 func clearFolderScene(){
  guard pluginSettings["active"] as? String != nil else{return}
  var v=pluginSettings;v.removeValue(forKey:"active");v["token"]=UUID().uuidString
  try? writePrivate(v,to:deviceDataRoot.appendingPathComponent("scene-plugin-settings.json"));pluginSettings=v
 }
}
