import Foundation
import CoreFoundation

struct Preferences: Codable {
    var schemaVersion=1, revision:UInt32=1, enabledMask=1023
    var carousel=true, intervalSeconds=900, dayBrightness=60, nightBrightness=60
    var appearance=0, power=0, selectedScene = -1
    var selectionToken:UInt32=0, brightnessToken:UInt32=0
    // Optional storage keeps older preferences decodable; absent means all.
    var clockMask:Int?=nil
    var includedClocks:Int {get{clockMask ?? 1023}set{clockMask=newValue}}
}

func nextToken(_ value:UInt32)->UInt32 { value == UInt32.max ? 1:value+1 }

enum SceneOption:Codable,Equatable {
 case bool(Bool),integer(Int),text(String)
 init?(_ value:Any){
  if let n=value as? NSNumber{if CFGetTypeID(n)==CFBooleanGetTypeID(){self = .bool(n.boolValue)}else{self = .integer(n.intValue)}}else if let s=value as? String{self = .text(s)}else{return nil}
 }
 init(from decoder:Decoder)throws{let c=try decoder.singleValueContainer();if let v=try? c.decode(Bool.self){self = .bool(v)}else if let v=try? c.decode(Int.self){self = .integer(v)}else if let v=try? c.decode(String.self){self = .text(v)}else{throw ProfileError.invalidSettings}}
 func encode(to encoder:Encoder)throws{var c=encoder.singleValueContainer();switch self{case .bool(let v):try c.encode(v);case .integer(let v):try c.encode(v);case .text(let v):try c.encode(v)}}
 var foundation:Any{switch self{case .bool(let v):return v;case .integer(let v):return v;case .text(let v):return v}}
}
struct FolderProfile:Codable,Equatable {
 var included:[String:Bool],options:[String:[String:SceneOption]],active:String?
 func validate()throws{
  func valid(_ id:String)->Bool{id.range(of:"^[a-z][a-z0-9_]{0,47}$",options:.regularExpression) != nil}
  guard included.count<=128,options.count<=128,included.keys.allSatisfy(valid),options.keys.allSatisfy(valid),active==nil || valid(active!) else{throw ProfileError.invalidSettings}
  for values in options.values{guard values.count<=12,values.keys.allSatisfy(valid) else{throw ProfileError.invalidSettings};for value in values.values{switch value{case .integer(let n):guard (-3600000...3600000).contains(n) else{throw ProfileError.invalidSettings};case .text(let s):guard s.count<=40 else{throw ProfileError.invalidSettings};case .bool:break}}}
 }
}
// Only user settings belong in a snapshot. USB revisions and action tokens
// always come from the live preferences, never from a saved profile.
struct ProfileSettings: Codable, Equatable {
    var enabledMask:Int, carousel:Bool, intervalSeconds:Int
    var dayBrightness:Int, nightBrightness:Int, appearance:Int, power:Int
    var selectedScene:Int
    var clockMask:Int?=nil
    var folder:FolderProfile?=nil
    var includedClocks:Int {clockMask ?? 1023}

    init(_ prefs:Preferences, currentScene:Int, day:Int?=nil, night:Int?=nil) {
        enabledMask=prefs.enabledMask;carousel=prefs.carousel;intervalSeconds=prefs.intervalSeconds
        dayBrightness=day ?? prefs.dayBrightness;nightBrightness=night ?? prefs.nightBrightness
        appearance=prefs.appearance;power=prefs.power
        clockMask=prefs.includedClocks
        selectedScene=(2...11).contains(currentScene) ? currentScene:2
        if carousel && enabledMask != 0 && enabledMask & (1 << (selectedScene-2)) == 0 {
            selectedScene=(2...11).first{enabledMask & (1 << ($0-2)) != 0} ?? 2
        }
    }
    func validate() throws {
        try folder?.validate()
        guard (0...1023).contains(enabledMask), (0...1023).contains(includedClocks), (60...3600).contains(intervalSeconds),
              (0...100).contains(dayBrightness), (0...100).contains(nightBrightness),
              (0...2).contains(appearance), (0...2).contains(power),
              (2...11).contains(selectedScene) else {throw ProfileError.invalidSettings}
    }
    func applying(to current:Preferences, applyBrightness:Bool)->Preferences {
        var result=current
        result.enabledMask=enabledMask;result.carousel=carousel;result.intervalSeconds=intervalSeconds
        result.appearance=appearance;result.power=power
        result.clockMask=includedClocks
        result.selectedScene=selectedScene
        if carousel && enabledMask != 0 && enabledMask & (1 << (selectedScene-2)) == 0 {
            result.selectedScene=(2...11).first{enabledMask & (1 << ($0-2)) != 0} ?? 2
        }
        result.selectionToken=nextToken(current.selectionToken)
        // Choosing a profile is an explicit action. Offline profile selection
        // still queues settings, but must not brighten a later device startup.
        if applyBrightness {
            result.dayBrightness=dayBrightness;result.nightBrightness=nightBrightness
            result.brightnessToken=nextToken(current.brightnessToken)
        }
        return result
    }
    func matches(_ current:ProfileSettings)->Bool {
        let present=current.folder ?? FolderProfile(included:[:],options:[:],active:nil)
        let sameFolder:Bool
        if let saved=folder{sameFolder=saved.included.filter{$0.value}==present.included.filter{$0.value} && saved.options==present.options && (carousel || saved.active==present.active)}
        else{sameFolder=present.included.filter{$0.value}.isEmpty && (carousel || present.active==nil)}
        return sameFolder && enabledMask==current.enabledMask && includedClocks==current.includedClocks && carousel==current.carousel && intervalSeconds==current.intervalSeconds &&
        dayBrightness==current.dayBrightness && nightBrightness==current.nightBrightness &&
        appearance==current.appearance && power==current.power && (carousel || selectedScene==current.selectedScene)
    }
}

struct DisplayProfile: Codable {
    var id:String, name:String, settings:ProfileSettings
}
struct ProfileLibrary: Codable {
    var schemaVersion=1
    var selectedProfileId:String?=nil
    var profiles:[DisplayProfile]=[]
}
enum ProfileError: LocalizedError {
    case invalidName, invalidSettings, invalidLibrary
    var errorDescription:String? {
        switch self {
        case .invalidName:return "Use a profile name between 1 and 80 characters."
        case .invalidSettings:return "This profile contains invalid display settings."
        case .invalidLibrary:return "The saved profiles file is invalid. It has been left untouched."
        }
    }
}

final class ProfileStore {
    let url:URL
    private(set) var library=ProfileLibrary()
    static func cleanName(_ name:String)throws->String {
        let value=name.trimmingCharacters(in:.whitespacesAndNewlines)
        guard !value.isEmpty, value.count<=80, !value.unicodeScalars.contains(where:{CharacterSet.controlCharacters.contains($0)}) else {throw ProfileError.invalidName}
        return value
    }
    init(url:URL)throws {
        self.url=url
        if FileManager.default.fileExists(atPath:url.path) {
            let decoder=JSONDecoder();decoder.keyDecodingStrategy = .convertFromSnakeCase
            library=try decoder.decode(ProfileLibrary.self,from:Data(contentsOf:url))
            guard library.schemaVersion==1, Set(library.profiles.map{$0.id}).count==library.profiles.count else {throw ProfileError.invalidLibrary}
            var names=Set<String>()
            for profile in library.profiles {
                let name=try Self.cleanName(profile.name)
                guard name==profile.name,!profile.id.isEmpty,names.insert(name.lowercased()).inserted else {throw ProfileError.invalidLibrary}
                try profile.settings.validate()
            }
        }
    }
    func named(_ name:String)->DisplayProfile? {
        library.profiles.first{$0.name.caseInsensitiveCompare(name) == .orderedSame}
    }
    private func commit(_ next:ProfileLibrary)throws {
        let encoder=JSONEncoder();encoder.keyEncodingStrategy = .convertToSnakeCase;encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
        try FileManager.default.createDirectory(at:url.deletingLastPathComponent(),withIntermediateDirectories:true)
        try encoder.encode(next).write(to:url,options:.atomic)
        library=next
    }
    @discardableResult func save(name:String,settings:ProfileSettings)throws->DisplayProfile {
        let clean=try Self.cleanName(name);try settings.validate()
        var next=library
        let profile=DisplayProfile(id:named(clean)?.id ?? UUID().uuidString,name:clean,settings:settings)
        if let index=next.profiles.firstIndex(where:{$0.id==profile.id}){next.profiles[index]=profile}else{next.profiles.append(profile)}
        next.selectedProfileId=profile.id
        try commit(next);return profile
    }
    func select(_ id:String)throws {var next=library;next.selectedProfileId=id;try commit(next)}
    func delete(_ id:String)throws {
        var next=library;next.profiles.removeAll{$0.id==id}
        if next.selectedProfileId==id{next.selectedProfileId=nil}
        try commit(next)
    }
}
