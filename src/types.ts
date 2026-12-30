export interface Collider { x0: number; x1: number; z0: number; z1: number; y0: number; y1: number; tag: string }
export interface Place { id: string; name: string; x: number; z: number; yaw: number; pitch: number }
/** 上铺视角：坐在床上，只能转头；走动键下床到 down。 */
export interface Seat { name: string; x: number; y: number; z: number; yaw: number; pitch: number; down: { x: number; z: number } }
export interface DoorSpot { node: string; x: number; z: number; near: number }
export interface RoomBox { name: string; x0: number; x1: number; z0: number; z1: number }
export interface Manifest {
  lightScale: number;
  height: number;
  modelBytes?: number;
  bounds: { x0: number; x1: number; z0: number; z1: number };
  colliders: Collider[];
  places: Place[];
  seat: Seat;
  doors: DoorSpot[];
  rooms: RoomBox[];
}
