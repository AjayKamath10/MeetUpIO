'use client';

import { useState } from 'react';
import { format } from 'date-fns';
import { Lock } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { parseAsUTC } from '@/lib/date-utils';
import type { FinalizeRequest, SuggestedTime, VenueRecommendation } from '@/types';

export function LockInPlanCard({
    times,
    venues,
    isPending,
    error,
    onConfirm,
}: {
    times: SuggestedTime[];
    venues: VenueRecommendation[];
    isPending: boolean;
    error?: string | null;
    onConfirm: (body: FinalizeRequest) => void;
}) {
    // Selection is tracked by value (not index) so live re-ranking can't change what the host picked.
    const [timeKey, setTimeKey] = useState<string | null>(null);
    const [venueKey, setVenueKey] = useState<string | null>(null); // null = decide later

    if (times.length === 0) return null;

    const foundTime = times.findIndex((t) => t.start === timeKey);
    const timeIdx = foundTime >= 0 ? foundTime : 0;
    const venueIdx = venueKey === null ? -1 : venues.findIndex((v) => v.name === venueKey);

    const confirm = () => {
        const t = times[timeIdx];
        const v = venueIdx >= 0 ? venues[venueIdx] : null;
        onConfirm({
            start: t.start.endsWith('Z') || /[+-]\d{2}:?\d{2}$/.test(t.start) ? t.start : `${t.start}Z`,
            end: t.end.endsWith('Z') || /[+-]\d{2}:?\d{2}$/.test(t.end) ? t.end : `${t.end}Z`,
            venue_name: v?.name ?? null,
            venue_address: v?.address ?? null,
            venue_maps_url: v?.maps_url ?? null,
        });
    };

    const optionClass = (selected: boolean) =>
        `w-full text-left rounded-md border p-3 text-sm transition-colors ${selected ? 'border-primary bg-primary/10' : 'hover:bg-muted'}`;

    return (
        <Card className="mb-6 border-primary/30 shadow-lg">
            <CardHeader>
                <CardTitle className="flex items-center gap-2">
                    <Lock className="h-5 w-5" />
                    Lock in the plan
                </CardTitle>
                <CardDescription>Pick a time and venue to confirm for everyone.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
                <div className="space-y-2">
                    <div className="text-sm font-semibold">Time</div>
                    {times.map((t, i) => (
                        <button key={i} type="button" className={optionClass(i === timeIdx)} onClick={() => setTimeKey(t.start)}>
                            {format(parseAsUTC(t.start), 'EEE, MMM d')}, {format(parseAsUTC(t.start), 'h:mm a')} - {format(parseAsUTC(t.end), 'h:mm a')}
                            <span className="text-muted-foreground"> ({t.participant_count} available)</span>
                        </button>
                    ))}
                </div>
                <div className="space-y-2">
                    <div className="text-sm font-semibold">Venue</div>
                    {venues.map((v, i) => (
                        <button key={i} type="button" className={optionClass(i === venueIdx)} onClick={() => setVenueKey(v.name)}>
                            {v.name}
                            {v.type && <span className="text-muted-foreground"> · {v.type}</span>}
                        </button>
                    ))}
                    <button type="button" className={optionClass(venueIdx === -1)} onClick={() => setVenueKey(null)}>
                        Decide later
                    </button>
                </div>
                {error && <p className="text-sm text-red-600">{error}</p>}
                <Button onClick={confirm} disabled={isPending} className="w-full">
                    {isPending ? 'Confirming...' : 'Confirm plan'}
                </Button>
            </CardContent>
        </Card>
    );
}
