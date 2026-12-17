"""Portable Roblox sets. All positions are relative to the center of the performance floor."""

import itertools
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageOps


FLOOR = json.loads(Path(__file__).with_name("stage-floor.json").read_bytes())
LIFT = FLOOR["volume"]["lift"]
IDS = itertools.count()
ROOMS = {
    "mustard": "Mustard", "ckbg": "PizzaTime", "fuegobg": "Yuh", "repobg": "TaxVault",
    "laranjobg": "WhiteGallery", "wingzbg": "NightTrain", "asylum": "Asylum", "kora we": "Kora",
    "speedz": "Shore", "sebone": "FolderStreet", "idiobg": "NotebookCity",
    "satan": "SingleBulb", "pure": "OpenField", "aub": "Crossroads", "crunch": "Concourse",
    "jeff": "Hallway", "rafg": "CornerShop", "rer": "Arcade", "dombedroom": "BoxRoom",
    "bfbg": "LostSignal", "stage2": "GuardianStage", "guardianred": "GuardianRed",
    "m": "MintStudio", "back": "CloudDoors", "bro": "LivingRoom", "room": "MemoryCard",
    "tank": "Firebrand", "philly": "Philly", "highschool": "HighSchool", "railyard": "RailYard",
    "deadlight": "DeadLight", "signalend": "FinalSignal", "signalred": "RedCity", "signalblue": "BlueCity",
}


def item(parent, kind, name, **props):
    obj = ET.SubElement(parent, "Item", {"class": kind, "referent": f"RBX{next(IDS)}"})
    properties = ET.SubElement(obj, "Properties")
    for k, v in {"Name": name, **props}.items():
        ET.SubElement(properties, "string", name=k).text = v
    return obj


def prop(obj, kind, name, value):
    el = ET.SubElement(obj.find("Properties"), kind, name=name)
    if isinstance(value, (tuple, list)):
        keys = "X Y Z R00 R01 R02 R10 R11 R12 R20 R21 R22".split()
        for key, n in zip(keys, value):
            ET.SubElement(el, key).text = f"{n:.8g}"
    else:
        el.text = str(value)
    return el


def transform(pos, yaw=0, roll=0):
    x,y,z = pos
    c,s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    a,b = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    return (x,y+LIFT,z, c*a,-c*b,s, b,a,0, -s*a,s*b,c)


class Room:
    def __init__(self, name, color, walls, material=272):
        self.root = ET.Element("roblox", version="4")
        self.model = item(self.root, "Model", name)
        self.props = item(self.model, "Folder", "Scenery")
        self.anchors = item(self.model, "Folder", "Anchors")
        self.count = 0
        origin = self.part("Origin", (0,0,0), (.1,.1,.1), "000000", marker=True)
        prop(self.model, "Ref", "PrimaryPart", origin.get("referent"))
        for name, point, yaw in [("Opponent", (-6,0,0),-90), ("Player", (6,0,0),90), ("Camera", (0,5,22),0), ("Center", (0,3,0),0)]:
            self.part(name, point, (.1,.1,.1), "000000", yaw=yaw, marker=True)
        deck = FLOOR["parts"][0]
        self.part("Floor", deck["pos"], deck["size"], color, material, walkable=True)
        if walls:
            self.part("RearWall",(0,8,-10.3),(37,16,.6),walls)
            for sign in (-1,1):
                self.part("ReturnWall",(18.25*sign,8,0),(.5,16,20),walls)
            self.part("Ceiling",(0,16.2,0),(37,.4,20),walls)

    def part(self, name, pos, size, color, material=272, *, yaw=0, roll=0, marker=False, walkable=False, shape=1):
        assert min(size) > 0
        cf = transform(pos,yaw,roll)
        if not marker and not walkable:
            x,y,z = pos
            dx,dy,dz = (sum(abs(cf[i+j])*size[j]/2 for j in range(3)) for i in (3,6,9))
            if y+dy > .1 and y-dy < 7:
                assert abs(z)-dz >= 3 or abs(x)-dx >= 10, (name,pos)
        obj = item(self.anchors if marker else self.props,"Part",name)
        prop(obj,"Vector3","size",size)
        prop(obj,"CoordinateFrame","CFrame",cf)
        prop(obj,"Color3uint8","Color3uint8",0xff000000 | int(color,16))
        prop(obj,"token","Material",material)
        prop(obj,"token","shape",shape)
        for key, val in (("Anchored",True),("CanCollide",walkable),("CanQuery",walkable),("CanTouch",False),("CastShadow",False)):
            prop(obj,"bool",key,str(val).lower())
        if marker:
            prop(obj,"float","Transparency",1)
        self.count+=1
        return obj

    def rail(self, name, x, y, z, width, height, color):
        self.part(name,(x,y,z),(width,height,.18),color)

    def column(self, name, x, z, height, diameter, color, bottom=0, material=272):
        return self.part(name,(x,bottom+height/2,z),(height,diameter,diameter),color,material,roll=90,shape=2)

    def light(self, obj, rgb, reach=12):
        lamp = item(obj,"PointLight","Glow")
        prop(lamp,"float","Brightness",1.4)
        prop(lamp,"float","Range",reach)
        c=ET.SubElement(lamp.find("Properties"),"Color3",name="Color")
        for k,v in zip("RGB",bytes.fromhex(rgb)):
            ET.SubElement(c,k).text = str(v/255)


def mustard():
    room=Room("Mustard","dfb787","c8c85e",528)
    for i in range(-12,13):
        room.part("Wallpaper",(i*1.52,8,-9.98),(.76,16,.05),"d9d969")
    for sign in (-1,1):
        for i in range(-6,7):
            room.part("Wallpaper",(17.98*sign,8,i*1.52),(.05,16,.76),"d9d969")
        room.part("SideMolding",(sign*17.9,.23,0),(.2,.46,20),"fff3ca")
    room.rail("Baseboard",0,.23,-9.81,36,.46,"fff3ca")
    room.rail("Molding",0,15.5,-9.81,36,.3,"fff3ca")
    return room


def diner():
    room=Room("PizzaTime","463324","f2cd53")
    p=room.part
    for i in range(18):
        for j in range(10):
            if (i+j)%2:
                p("IvoryTile",(2*i-17,.018,2*j-9),(1.99,.036,1.99),"fff0b5")
    for i in range(18):
        room.rail("Wainscot",2*i-17,1.75,-9.88,1.98,3.5,"495575")
    room.rail("ChairRail",0,3.54,-9.72,36,.17,"693a23")
    for x in (-9,9):
        p("WindowCasing",(x,8,-9.75),(11,9,.3),"843821")
        p("MorningLight",(x,8,-9.55),(10.6,8.6,.15),"ffefd3",288)
        for y in [4.2,6.6,7.5,8.4,9.3,10.2,11.1,12]:
            room.rail("Blind",x,y,-9.4,10.7,.09,"af5232")
        room.rail("Mullion",x,8,-9.38,.13,8.8,"9d4124")
        for sign in (-1,1):
            sx=x+sign*5.3
            p("BoothBase",(sx,.6,-6.8),(3.3,1.2,4.5),"402333")
            p("RedVinyl",(sx,1.55,-6.8),(3.3,.7,4.5),"cd1f25")
            p("BoothBack",(sx+sign*1.28,3.24,-6.8),(.73,3.4,4.5),"ac1827")
            p("Piping",(sx+sign*1.28,4.98,-6.8),(.75,.12,4.5),"fff2c2")
        room.column("Pedestal",x,-6.8,3.21,.37,"392536",material=1088)
        room.column("Base",x,-6.8,.18,2.65,"513444",material=1088)
        p("Table",(x,3.38,-6.8),(6.78,.35,4.1),"cd6328",512)
        p("Menu",(x,4.18,-6.8),(.85,1.25,.36),"93b765")
        for y,d,h in [(13.6,.08,4.8),(11.2,.68,.64),(10.9,1.72,.48),(10.62,2.45,.24)]:
            room.column("Pendant",x,-6.8,h,d,"df7020",y-h/2)
        room.light(room.column("Diffuser",x,-6.8,.12,2.13,"ffe7a0",10.37,288),"ffd28b")
    return room


def bedroom():
    room=Room("Yuh","d85f29","ef7825",528)
    p=room.part
    for x,z,w in [(-14,-9.76,5.5),(12,-9.76,5.3)]:
        p("Trim",(x,5.65,z),(w+1,11.3,.31),"98342b")
        room.light(p("Sunlight",(x,5.55,z+.21),(w,11,.14),"ffdf72",288),"ffb15c")
    for i in range(6):
        room.rail("VenetianBlind",-14,10.6-i*.44,-9.4,5.5,.15,"ae4526")
    p("OpenDoor",(15.8,5.54,-7.41),(5.25,11,.27),"ffa73b",yaw=-68)
    p("Cabinet",(-9,2,-6.86),(5.6,4,3.22),"b24626")
    for x in (-10.36,-7.64):
        p("Cupboard",(x,2.12,-5.18),(2.6,3.65,.2),"e68241")
        p("Pull",(x+(1 if x<-9 else -1),2,-5.03),(.09,.52,.1),"742727")
    for i,h in enumerate((1,1.6,1.1,1.38,1.72,1.3)):
        p("Book",(-11+i*.52,4+h/2,-6.6),(.49,h,1.23),["b6382e","ee9628","90312c"][i%3])
    p("Desktop",(-.35,3.6,-7.3),(10.8,.42,3.9),"f8aa46",512)
    for x in (-5.32,4.62):
        p("Leg",(x,1.7,-7.3),(.45,3.4,3.6),"803223")
    for i in range(3):
        p("Drawer",(3.02,.6+1.12*i,-7.25),(2.96,1.08,3.4),"ca5d27")
        p("Handle",(3.02,.6+1.12*i,-5.48),(1.18,.12,.17),"7c3326")
    p("Monitor",(-2.1,5.7,-7.42),(4.6,3.6,1.5),"86362c")
    p("Display",(-2.1,5.8,-6.63),(4.12,2.95,.12),"ffd887",288)
    for i,w in enumerate((2.2,1.3,3.2,1.9,2.6)):
        room.rail("AudioTrack",-3.87+w/2,6.65-i*.45,-6.47,w,.19,"d97631")
    p("Keyboard",(-2.12,3.92,-5.89),(4,.19,.83),"ffe18c")
    p("Tower",(2.9,5.2,-7.51),(2.44,2.78,2.4),"b44b25")
    for y in (4.58,5.84):
        p("Fan",(2.9,y,-6.27),(.1,1.14,1.14),"67202b",shape=2,yaw=90)
    p("Poster",(6.68,7.75,-9.86),(3.8,4.3,.14),"ffac43")
    for i in range(4):room.rail("PosterStripe",6.55,9-i*.75,-9.72,2.66-i*.22,.33,"a6382a")
    room.column("Bin",6.55,-6.7,2.6,2.1,"984026")
    return room


def train():
    room=Room("NightTrain","192f4b","214775",1088)
    p=room.part
    p("Aisle",(0,.022,0),(36,.04,5.5),"8daaca",1088)
    for x in (-12,0,12):
        p("Gasket",(x,7.4,-9.74),(7.9,5.8,.42),"102037")
        p("Glass",(x,7.4,-9.5),(7.54,5.42,.12),"0a142e")
        for k in range(9):
            h=1.5+(k*29%7)*.43
            p("Skyline",(x-3.35+k*.83,4.72+h*.5,-9.37),(.76,h,.14),"263559")
            for row in range(2 if k%2 else 1):
                p("Windows",(x-3.35+k*.83,4.52+h-row*.48,-9.25),(.36,.18,.1),"ffeabd",288)
        p("Plinth",(x,1.05,-8),(7.8,2.1,2.8),"426588",1088)
        for dx in (-3,-1,1,3):
            p("Seat",(x+dx,2.33,-7.8),(1.96,.45,3),"91b9e6",1312)
            p("Back",(x+dx,3.46,-9.03),(1.96,1.82,.53),"a3c8f2",1312)
        for dx in (-4.08,4.08):room.column("GrabBar",x+dx,-6.22,13,.13,"bedce6",material=1088)
        p("Fluorescent",(x,12.45,-6.25),(6.7,.23,1.2),"e1faff",288)
    for x in (-6,6):
        for sign in (-1,1):
            p("SlidingDoor",(x+sign*.93,5.4,-9.62),(1.82,10.8,.34),"82a2c7",1088)
            p("Port",(x+sign*.93,7.5,-9.4),(1.39,4,.14),"091b2b")
    return room


def arch(room,x,width,base,color):
    radius=width/2
    for dx in (-radius,radius):
        room.part("Jamb",(x+dx,base/2,-9.21),(.43,base,.68),color)
    for i in range(15):
        theta=(i+.5)*math.pi/15
        room.part("Voussoir",(x+radius*math.cos(theta),base+radius*math.sin(theta),-9.21),
                  (.44,2*radius*math.sin(math.pi/30),.68),color,roll=math.degrees(theta))


def vault():
    room=Room("TaxVault","79787d","565459",528)
    for x in (-14,-3,11):
        room.part("Door",(x,3.51,-9.74),(6.7,7.02,.24),"0a0a0e")
        room.part("ArchShadow",(x,7,-9.74),(.22,6.7,6.7),"0a0a0e",shape=2,yaw=90)
        arch(room,x,6.9,7,"918f97")
    room.part("Crate",(4,1.68,-7.61),(4.29,3.36,3.46),"48474e",512)
    for i in range(4):room.rail("Plank",4,.48+i*.81,-5.8,4.38,.66,"77767b")
    for x in (2.15,5.85): room.part("Brace",(x,1.73,-5.54),(.28,3.45,.31),"53525a")
    room.part("Banner",(4,7.65,-9.6),(2.8,4.4,.16),"393943",1312)
    return room


def gallery():
    room=Room("WhiteGallery","bcbcc2","fdfdfd",784)
    for x in (-13,13):
        for z in (-6,3):
            room.column("Pillar",x,z,16,1.6,"ededf0")
            for h in (0,7.5,15.5):room.column("Capital",x,z,.47,2.14,"c3c6cd",h)
        room.part("Balcony",(x+math.copysign(2.4,x),7.8,0),(5,.65,20),"e6e6e8")
        room.part("Handrail",(x,9.72,0),(.19,.23,20),"bcbcc2")
        for z in range(-9,11,2):room.part("Baluster",(x,8.94,z),(.16,1.72,.16),"c6c8cb")
    room.part("Bridge",(0,7.8,-7.92),(26,.65,4),"ededf0")
    room.rail("Rail",0,9.72,-5.9,26,.23,"bcbcc2")
    for x in range(-12,13):room.rail("Baluster",x,8.94,-5.9,.14,1.72,"c5c7ca")
    room.part("Plinth",(0,.4,-7.6),(8,.8,3.7),"d4d4d4")
    return room


def asylum():
    room=Room("Asylum","102d22","040909",848)
    for x,z,h in [(-10,-8,9),(0,-6.8,6),(10,-8,9)]:
        room.column("Foot",x,z,.48,2,"091611")
        room.column("Post",x,z,h,.27,"081711")
        room.column("Crown",x,z,.26,1.5,"101e11",h+1.25)
        room.light(room.column("Lantern",x,z,1.25,1.02,"36ff80",h,288),"24fc77",15)
        for dx in (-.53,.53):room.column("Frame",x+dx,z,1.25,.07,"101e11",h)
    for i in range(9):room.rail("Curb",i*4-16,.24,-4,3.98,.48,"1a3d32")
    return room


def field():
    room = Room("OpenField", "77945c", "8dbde0", 1280)
    for i in range(12):
        x = i*3 - 16.5
        h = 3 + math.cos(i*1.25)
        room.part("Ridge", (x,h/2,-9.1), (3.1,h,1.6), "5d895f")
        room.part("FencePost", (x,1.5,-5.8), (.23,3,.23), "bf9960",512)
    for y in (1, 2.3):
        room.rail("FenceRail",0,y,-5.6,36,.23,"e0c08f")
    for x,y in ((-9,10), (6,12), (14,8)):
        room.part("Cloud",(x,y,-8.6),(6,.65,1),"d9eef3")
        room.part("Cloud",(x-.6,y+.54,-8.6),(3,.44,1),"d9eef3")
    return room


BUILDERS = {"Mustard":mustard, "PizzaTime":diner, "Yuh":bedroom, "TaxVault":vault,
            "NightTrain":train, "WhiteGallery":gallery, "Asylum":asylum, "OpenField":field}


def room_name(stage, song):
    if song=="chromokopia":return "Chromokopia"
    name = ROOMS.get(stage.casefold(),stage.title().replace(" ",""))
    if not name.isascii() or not name.replace("_", "").replace("-", "").isalnum():
        raise ValueError(f"Invalid room name {name!r}")
    return name


def rehearsal_lobby():
    # A ViewportFrame has its own physics world. This floor stays under the real character.
    lobby = Room("RehearsalDeck", "293748", "192630")
    for sign in (-1, 1):
        for i in range(6):
            h = (3,6,8,4,7,5)[i]
            x = sign * (3.5+i*2.3)
            lobby.part("Level",(x,h/2,-9.7),(1.42,h,.16),"44637b")
            lobby.part("Peak",(x,h+.23,-9.7),(1.42,.2,.16),"daff76",288)
        lobby.part("SideGuard",(sign*18,8,0),(.5,16,20),"192630",walkable=True,marker=True)
        lobby.part("EndGuard",(0,8,sign*10),(36,16,.5),"192630",walkable=True,marker=True)
    spawn = item(lobby.model, "SpawnLocation", "RehearsalSpawn")
    prop(spawn, "CoordinateFrame", "CFrame", transform((0,-.5,0)))
    prop(spawn, "Vector3", "size", (5,1,5))
    for key, value in (("Anchored", "true"), ("Neutral", "true"), ("CanCollide", "false")):
        prop(spawn, "bool", key, value)
    prop(spawn, "float", "Transparency", 1)
    prop(spawn, "int", "Duration", 0)
    return lobby.model


def dress_set(room, name):
    p = room.part
    if name in ("GuardianStage", "GuardianRed", "Curtains"):
        for side in (-1,1):
            for i in range(5):
                x = side*(12.4 + i*1.1)
                room.column("Velvet",x,-7.9+i*.47,15.9,1.36,"68213c" if i%2 else "8d2a47",material=1312)
            room.column("TieBack",side*14.5,-7.0,.32,5.9,"bc8a43",5.4)
        for x in range(-15,16,3):
            p("Footlight",(x,.37,-4.4),(.76,.68,.42),"ffd889" if name!="GuardianRed" else "fa3749",288)
    elif name in ("Backrooms", "Hallway", "Concourse"):
        for side in (-1,1):
            for z in (-7,-1,5):
                p("Pilaster",(side*14.7,7.5,z),(2.45,15,1.48),"b9ae84" if name=="Backrooms" else "45454b")
                p("Skirting",(side*14.7,.3,z),(2.56,.6,1.58),"454345")
                p("CeilingPanel",(side*7,15.9,z),(4,.12,2.3),"fffadc",288)
    elif name in ("MemoryCard", "LivingRoom", "BoxRoom", "CornerShop"):
        for side in (-1,1):
            for y in (0.2,2.1,4,5.9):
                p("Shelf",(side*14.4,y,-6.8),(5,.22,2.7),"593748",512)
                if y>5: continue
                for j in range(6):
                    h = 1.1 + (j*7%5)*.14
                    p("Case",(side*(12.5+j*.72),y+.12+h/2,-6.8),(.62,h,1.89),
                      ("985165","887594","ad9671","435377")[j%4])
            for dx in (-2.4,2.4):
                p("Upright",(side*14.4+dx,3,-6.8),(.2,6,2.7),"493444",512)
    elif name in ("RailYard", "Philly", "Motorway", "HighSchool", "Crossroads", "Snowdin"):
        for x in range(-16,17,4):
            room.column("RailPost",x,-5.1,2.6,.17,"3b394f",material=1088)
        for y in (1.1,2.53):
            room.rail("Rail",0,y,-5.1,34,.16,"635c71")
        for x in (-13,13):
            room.column("LampPost",x,-6,8,.24,"393449",material=1088)
            room.light(room.column("Lamp",x,-6,1.2,1.1,"ffe3ae",8,288),"ffedbe")
            room.column("Hood",x,-6,.25,1.38,"373242",9.2)
    elif name.startswith("Forest"):
        for sign in (-1,1):
            for i in range(4):
                x,z = sign*(12.3+i*1.28),-7.6+i*3
                room.column("Trunk",x,z,15,1.25,"372c23",material=512)
                room.column("Root",x,z,.7,1.8,"30271e",material=512)
    elif name in ("MintStudio", "CloudDoors", "Ena", "Arcade", "Firebrand", "RedCity", "BlueCity"):
        color = {"MintStudio":"239792", "CloudDoors":"2069ab", "Ena":"606584", "Arcade":"844e96",
                 "Firebrand":"ab5f31", "RedCity":"e63228", "BlueCity":"1475bc"}[name]
        for i in range(8):
            x = i*4.2 - 14.7
            h = 1.6+(i*5%7)*.36
            p("Cabinet",(x,h/2,-7.1),(3.7,h,2.8),color)
            p(f"BeatLight{i+1}",(x,h+.09,-7.1),(3.62,.18,2.76),"edfff5",288)
    elif name=="SingleBulb":
        room.column("Rug",0,0,.04,10,"501f26")
        room.column("Cord",0,-4,5,.1,"14121b",11)
        room.light(room.column("Bulb",0,-4,1,.83,"ffedcd",10,288),"ffedcd")


def scenic(name, source, color, texture):
    if source is None:
        return Room(name,color,color)
    sky=source.crop((0,0,768,80)).resize((1,1)).getpixel((0,0))
    floor=source.crop((100,375,668,431)).resize((1,1)).getpixel((0,0))
    room=Room(name,bytes(floor[:3]).hex(),bytes(sky[:3]).hex())
    wall=room.part("Backdrop",(0,8,-9.95),(36,16,.08),"ffffff")
    decal=item(wall,"Decal","StageArt")
    prop(decal,"token","Face",2)
    ET.SubElement(ET.SubElement(decal.find("Properties"),"Content",name="Texture"),"url").text=texture
    for sign in (-1,1):
        room.part("WallTrim",(17.88*sign,.26,0),(.25,.52,20),bytes(floor[:3]).hex())
    if name=="Kora":
        for i in range(-7,8):
            h=1.3+(i*73%11)*.28
            room.part("Skyline",(i*2.36,h/2,-8.7),(2.35,h,1.76),"272d50")
            for j in range(2):room.rail("Window",i*2.36-.5+j,h-.57,-7.77,.38,.29,"9092ed")
    if name=="Shore":
        for sign in (-1,1):
            for z in range(-8,7,3):room.column("PierPost",sign*13,z,2,.66,"996942",material=512)
            room.part("PierRail",(sign*13,1.84,-1),(.27,.2,15),"dcaa72",512)
    if name in ("FolderStreet","NotebookCity"):
        for x in (-14,14):
            room.column("Streetlight",x,-5.6,8,.17,"393842",material=1088)
            room.light(room.column("Lamp",x,-5.6,1.6,.96,"fff7d3",8,288),"fff7d3")
            room.column("Cap",x,-5.6,.18,1.55,"43434a",9.6)
    dress_set(room, name)
    return room


def flatten(scene, paths):
    if not scene["layers"]:return None
    image=Image.new("RGBA",(768,432),scene["color"])
    for layer in scene["layers"]:
        x,y,w,h=layer["rect"]
        with Image.open(paths[layer["path"]]) as src:
            cell = src.convert("RGBA").resize((round(w*768),round(h*432)))
            if layer.get("blend") == "add":
                light = Image.new("RGB", image.size)
                light.paste(cell, (round(x*768),round(y*432)), cell.getchannel("A"))
                image = ImageChops.add(image.convert("RGB"), light).convert("RGBA")
            else:
                image.alpha_composite(cell, (round(x*768),round(y*432)))
    return image.convert("RGB")


def check_map_destination(folder, name=None):
    folder = Path(folder)
    if name is None:
        existing = sorted(path for pattern in ("*.rbxmx", "*.png", "index.json", "export-report.json")
                          for path in folder.glob(pattern))
    else:
        existing = [path for path in (folder / f"{name}.rbxmx", folder / f"{name}.png") if path.exists()]
    if existing:
        raise FileExistsError(
            f"Legacy map generation would replace retained assets in {folder}: {existing[0].name}. "
            "Choose an empty --map-output directory for a legacy preview, or export the authored "
            "saved place with tools/export_studio_maps.py into a separate directory."
        )


def export_map(name, scene, paths, build, install, *, output=None):
    folder = Path(output) if output is not None else build / "StageMaps"
    check_map_destination(folder, name)
    folder.mkdir(parents=True, exist_ok=True)
    if name in BUILDERS:
        room=BUILDERS[name]()
    else:
        image=flatten(scene, paths)
        texture=None
        if image:
            path=folder/f"{name}.png"
            ImageOps.fit(image.crop((0,0,768,348)),(768,341)).save(path)
            texture=install(path)
        room=scenic(name,image,scene["color"][1:],texture)
    ET.ElementTree(room.root).write(folder/f"{name}.rbxmx", encoding="utf-8")
    return room
