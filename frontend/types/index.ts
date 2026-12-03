// Event types
export type EventType = 'food' | 'coffee' | 'movies' | 'sports' | 'bowling' | 'arcade';

export interface Event {
    id: string;
    slug: string;
    title: string;
    window_start: string;
    window_end: string;
    status: string;
    created_at: string;
    event_type?: EventType | null;
    host_token?: string; // only present on the create response
}

export interface EventCreate {
    title: string;
    window_start: string;
    window_end: string;
    event_type?: EventType | null;
}

export interface EventDetail extends Event {
    participants: ParticipantBasic[];
    final_start?: string | null;
    final_end?: string | null;
    final_venue_name?: string | null;
    final_venue_address?: string | null;
    final_venue_maps_url?: string | null;
}

export interface FinalizeRequest {
    start: string;
    end: string;
    venue_name?: string | null;
    venue_address?: string | null;
    venue_maps_url?: string | null;
}

// Participant types
export interface ParticipantBasic {
    id: string;
    name: string;
    location_name: string;
    is_host: boolean;
    declined: boolean;
}

export interface Participant extends ParticipantBasic {
    event_id: string;
    lat?: number;
    lng?: number;
}

export interface Availability {
    start_time: string;
    end_time: string;
}

export interface ParticipantCreate {
    name: string;
    location_name: string;
    location_id?: number;
    is_host?: boolean;
    availabilities: Availability[];
}

export interface DeclineCreate {
    name: string;
}

// Results types
export interface SuggestedTime {
    start: string;
    end: string;
    participant_count: number;
    is_full_match: boolean;
}

export interface SuggestedLocation {
    lat: number;
    lng: number;
    neighborhood: string;
}

export interface VenueRecommendation {
    name: string;
    type: string;
    description: string;
    estimated_price?: string;
    distance_km?: number;
    address?: string;
    rating?: number;
    maps_url?: string;
}

export interface Results {
    event_title: string;
    suggested_time: SuggestedTime | null;
    suggested_times: SuggestedTime[];
    suggested_location: SuggestedLocation | null;
    venue_recommendations: VenueRecommendation[];
    total_participants: number;
}
