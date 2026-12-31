export interface Collider { x0: number; x1: number; z0: number; z1: number; y0: number; y1: number; tag: string }
export interface Place { id: string; name: string; x: number; z: number; yaw: number; pitch: number }
/** 上铺视角：坐在床上，只能转头；走动键下床到 down。 */
export interface Seat { name: string; x: number; y: number; z: number; yaw: number; pitch: number; down: { x: number; z: number } }
export interface DoorSpot { node: string; x: number; z: number; near: number }
export interface RoomBox { name: string; x0: number; x1: number; z0: number; z1: number }
/** 材质的表面细节：n 法线图名，r/s/w 为法线、粗糙度、磨损贴图的重复次数，k 法线强度，flat 表示原本没有底色贴图，cloth 表示布料 */
export interface Detail { n: string; r: [number, number]; s: [number, number]; w: [number, number]; k: number; flat: boolean; cloth?: boolean }
export interface Manifest {
  lightScale: number;
  height: number;
  /** 光照贴图边长；大于 2048 时另有 _2k 的小号版本 */
  lightSize: number;
  modelBytes?: number;
  modelBytesLite?: number;
  triangles?: number;
  bounds: { x0: number; x1: number; z0: number; z1: number };
  colliders: Collider[];
  places: Place[];
  seat: Seat;
  doors: DoorSpot[];
  rooms: RoomBox[];
  details: Record<string, Detail>;
}
