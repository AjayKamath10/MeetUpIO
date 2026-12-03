'use client';

import { format } from 'date-fns';
import { CalendarDays, ExternalLink, MapPin } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { parseAsUTC } from '@/lib/date-utils';
import { AddToCalendar } from '@/components/add-to-calendar';
import type { EventDetail } from '@/types';

export function ConfirmedPlanCard({
    event,
    children,
}: {
    event: EventDetail;
    children?: React.ReactNode;
}) {
    if (!event.final_start || !event.final_end) return null;
    const start = parseAsUTC(event.final_start);
    const end = parseAsUTC(event.final_end);

    return (
        <Card className="mb-6 border-green-300 bg-green-50 shadow-lg dark:border-green-900 dark:bg-green-950/30">
            <CardContent className="pt-6 space-y-3">
                <div className="text-xl font-bold text-green-700 dark:text-green-400">
                    ✅ Plan confirmed
                </div>
                <div className="flex items-start gap-2">
                    <CalendarDays className="h-5 w-5 mt-0.5 shrink-0" />
                    <div>
                        <div className="font-semibold">{format(start, 'EEEE, MMMM d, yyyy')}</div>
                        <div className="text-muted-foreground">
                            {format(start, 'h:mm a')} - {format(end, 'h:mm a')}
                        </div>
                    </div>
                </div>
                {event.final_venue_name && (
                    <div className="flex items-start gap-2">
                        <MapPin className="h-5 w-5 mt-0.5 shrink-0" />
                        <div>
                            <div className="font-semibold">{event.final_venue_name}</div>
                            {event.final_venue_address && (
                                <div className="text-sm text-muted-foreground">
                                    {event.final_venue_address}
                                </div>
                            )}
                            {event.final_venue_maps_url && (
                                <a
                                    href={event.final_venue_maps_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="mt-1 inline-flex items-center gap-1 text-sm text-primary hover:underline"
                                >
                                    <ExternalLink className="h-3.5 w-3.5" />
                                    Open in Maps
                                </a>
                            )}
                        </div>
                    </div>
                )}
                <div className="flex flex-wrap items-center gap-2 pt-1">
                    <AddToCalendar
                        title={event.title}
                        start={event.final_start}
                        end={event.final_end}
                        location={[event.final_venue_name, event.final_venue_address].filter(Boolean).join(', ') || undefined}
                        url={event.final_venue_maps_url ?? undefined}
                    />
                    {children}
                </div>
            </CardContent>
        </Card>
    );
}
