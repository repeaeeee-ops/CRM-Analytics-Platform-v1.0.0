export class SyncEventsDto {
    from?: string; // ISO string
    to?: string;   // ISO string
    entityTypes?: string[];
    eventTypes?: string[];
}
