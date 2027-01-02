export interface Collider { x0: number; x1: number; z0: number; z1: number; y0: number; y1: number; tag: string }
export interface Place { id: string; name: string; x: number; z: number; yaw: number; pitch: number }
/** 上铺视角：坐在床上，只能转头；走动键下床到 down。 */
export interface Seat { name: string; x: number; y: number; z: number; yaw: number; pitch: number; down: { x: number; z: number } }
export interface DoorSpot { node: string; x: number; z: number; near: number }
export interface RoomBox { name: string; x0: number; x1: number; z0: number; z1: number }
/** 材质的表面：M 大图、m 细图（见 modeling/lib/surfaces.py）和各自强度；uv 是贴图坐标 1.0 对应的米数；
 * base 表示底色用大图自带的那张；tile 是铺砖：砖宽、砖高、缝宽、缝的颜色（线性）；cloth 表示布料 */
export interface Detail { M: string; kM: number; m: string; km: number; uv: [number, number]; base?: boolean; tile?: number[]; cloth?: boolean }
/** 一套表面贴图：size 一遍多少米，k 斜率倍数，rough、mul 是平均值 */
export interface SurfaceSet { size: number; k: number; rough: number; mul: number; color: boolean }
/** 空间取光点：n 是三个方向的个数，数据在 probes.bin，按层排 */
export interface Probes { n: [number, number, number]; lo: [number, number, number]; hi: [number, number, number]; layers: string[]; scale: number[] }
/** 能推能拿的物件。boxes：[中心 x,y,z, 半边长 x,y,z, 绕竖轴角度]，相对物件原点 */
export interface BodySpec { node: string; label: string; mass: number; kind: 'box' | 'round' | 'chair' | 'office'; weld: string[]; boxes: number[][] }
/** 布料的粗网格。pins 固定的点，rail 只能沿窗帘杆滑动的点 */
export interface ClothSpec { pos: number[]; tri: number[]; pins: number[]; rail: number[]; mats: string[]; mass: number; tear?: number; rod?: number[]; span?: [number, number] }
export type Vec3 = [number, number, number];
export interface Manifest {
  height: number;
  /** 光照贴图边长；大于 2048 时另有 _2k 的小号版本 */
  lightSize: number;
  modelBytes?: number;
  modelBytesLite?: number;
  triangles?: number;
  bounds: { x0: number; x1: number; z0: number; z1: number };
  colliders: Collider[];
  /** 固定物件的碰撞方盒 [x0,x1,y0,y1,z0,z1] */
  solids: number[][];
  /** 梯子立杆 [x0,y0,z0, x1,y1,z1, 半径] */
  rods: number[][];
  bodies: BodySpec[];
  cloths: Record<string, ClothSpec>;
  places: Place[];
  seat: Seat;
  doors: DoorSpot[];
  rooms: RoomBox[];
  details: Record<string, Detail>;
  sets: Record<string, SurfaceSet>;
  /** 灯光层 -> 图集 -> 还原倍数；没有列出的图集这盏灯照不到 */
  layers: Record<string, Record<string, number>>;
  probes: Probes;
}
