'use client';

import { useEffect, useRef, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useRouter } from 'next/navigation';
import { format } from 'date-fns';
import { parseAsUTC } from '@/lib/date-utils';
import {
    Clock,
    MapPin,
    Users,
    Share2,
    ArrowLeft,
    Utensils,
    Star,
    ExternalLink,
    XCircle,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { getResults, getEvent, finalizeEvent, reopenEvent } from '@/lib/api';
import { ConfirmedPlanCard } from '@/components/confirmed-plan-card';
import { LockInPlanCard } from '@/components/lock-in-plan-card';
import type { FinalizeRequest, SuggestedTime } from '@/types';

const POLL_MS = 8000;

export default function ResultsPage({ params }: { params: { slug: string } }) {
    const router = useRouter();

    // "Real-time" via polling: pauses automatically while the tab is hidden and
    // refetches on focus, so idle tabs don't hit the API.
    const { data: results, isLoading: resultsLoading, dataUpdatedAt } = useQuery({
        queryKey: ['results', params.slug],
        queryFn: () => getResults(params.slug),
        refetchInterval: POLL_MS,
        refetchOnWindowFocus: true,
    });

    const { data: event } = useQuery({
        queryKey: ['event', params.slug],
        queryFn: () => getEvent(params.slug),
        refetchInterval: POLL_MS,
        refetchOnWindowFocus: true,
    });

    // Briefly flash a notice when the group size changes.
    const prevCount = useRef<number | null>(null);
    const [joinNotice, setJoinNotice] = useState<string | null>(null);
    useEffect(() => {
        if (!results) return;
        const prev = prevCount.current;
        prevCount.current = results.total_participants;
        if (prev !== null && results.total_participants !== prev) {
            const diff = results.total_participants - prev;
            setJoinNotice(
                diff > 0
                    ? `${diff} new ${diff === 1 ? 'response' : 'responses'} - results updated`
                    : 'Someone dropped out - results updated'
            );
            const t = setTimeout(() => setJoinNotice(null), 4000);
            return () => clearTimeout(t);
        }
    }, [results?.total_participants]);

    const queryClient = useQueryClient();
    const [hostToken, setHostToken] = useState<string | null>(null);
    useEffect(() => {
        setHostToken(localStorage.getItem(`host_token_${params.slug}`));
    }, [params.slug]);

    const finalizeMutation = useMutation({
        mutationFn: (body: FinalizeRequest) => finalizeEvent(params.slug, hostToken!, body),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ['event', params.slug] }),
    });
    const reopenMutation = useMutation({
        mutationFn: () => reopenEvent(params.slug, hostToken!),
        onSuccess: () => queryClient.invalidateQueries({ queryKey: ['event', params.slug] }),
    });

    const [copied, setCopied] = useState(false);

    const handleShare = async () => {
        const url = window.location.origin + `/e/${params.slug}`;
        if (navigator.share) {
            try {
                await navigator.share({
                    title: results?.event_title || 'Join our event',
                    text: 'Join this event on MeetUp!',
                    url,
                });
            } catch (err) {
                // User cancelled share
            }
        } else {
            // Fallback: copy to clipboard
            navigator.clipboard.writeText(url);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        }
    };

    if (resultsLoading) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
                    <p className="text-muted-foreground">Calculating results...</p>
                </div>
            </div>
        );
    }

    if (!results) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <Card className="max-w-md">
                    <CardHeader>
                        <CardTitle>No Results Yet</CardTitle>
                        <CardDescription>
                            We need at least one participant to calculate results.
                        </CardDescription>
                    </CardHeader>
                    <CardContent>
                        <Button onClick={() => router.push(`/e/${params.slug}`)}>
                            Back to Event
                        </Button>
                    </CardContent>
                </Card>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gradient-to-b from-purple-50 via-blue-50 to-white dark:from-gray-900 dark:to-gray-950">
            <div className="container max-w-4xl mx-auto px-4 py-8">
                {/* Header */}
                <div className="mb-6 flex items-center justify-between">
                    <Button
                        variant="ghost"
                        onClick={() => router.push(`/e/${params.slug}`)}
                    >
                        <ArrowLeft className="mr-2 h-4 w-4" />
                        Back
                    </Button>
                    <Button variant="outline" onClick={handleShare}>
                        <Share2 className="mr-2 h-4 w-4" />
                        {copied ? 'Link copied!' : 'Share'}
                    </Button>
                </div>

                {/* Title */}
                <div className="text-center mb-8">
                    <h1 className="text-3xl md:text-4xl font-bold mb-2">
                        {results.event_title}
                    </h1>
                    <p className="text-muted-foreground">
                        Here's the perfect plan for your group
                    </p>
                    <div className="mt-2 flex items-center justify-center gap-2 text-xs text-muted-foreground" aria-live="polite">
                        <span className="relative flex h-2 w-2">
                            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-500 opacity-75"></span>
                            <span className="relative inline-flex h-2 w-2 rounded-full bg-green-500"></span>
                        </span>
                        {joinNotice ?? `Live - updated ${dataUpdatedAt ? format(new Date(dataUpdatedAt), 'h:mm:ss a') : ''}`}
                    </div>
                </div>

                {/* Host: confirmed plan / lock-in */}
                {event?.status === 'CONFIRMED' ? (
                    <ConfirmedPlanCard event={event}>
                        {hostToken && (
                            <Button
                                variant="outline"
                                size="sm"
                                disabled={reopenMutation.isPending}
                                onClick={() => reopenMutation.mutate()}
                            >
                                Change plan
                            </Button>
                        )}
                    </ConfirmedPlanCard>
                ) : (
                    hostToken && (
                        <LockInPlanCard
                            times={
                                results.suggested_times?.length
                                    ? results.suggested_times
                                    : results.suggested_time
                                        ? [results.suggested_time]
                                        : []
                            }
                            venues={results.venue_recommendations}
                            isPending={finalizeMutation.isPending}
                            error={finalizeMutation.isError ? 'Could not confirm the plan. Please try again.' : null}
                            onConfirm={(body) => finalizeMutation.mutate(body)}
                        />
                    )
                )}

                                {/* Suggested Times (ranked) */}
                {(() => {
                    const times = results.suggested_times ?? [];
                    if (times.length === 0) {
                        return (
                            <Card className="mb-6 border-amber-200 bg-amber-50/60 dark:bg-amber-950/20 shadow-lg">
                                <CardHeader>
                                    <div className="flex items-center gap-2">
                                        <div className="p-2 bg-amber-500/20 rounded-full">
                                            <Clock className="h-6 w-6 text-amber-600" />
                                        </div>
                                        <div>
                                            <CardTitle>No time works for at least half the group yet</CardTitle>
                                            <CardDescription>
                                                Get more people to respond with their availability and we'll find a slot.
                                            </CardDescription>
                                        </div>
                                    </div>
                                </CardHeader>
                            </Card>
                        );
                    }
                    const best = times[0];
                    const backups = times.slice(1, 3);
                    const total = results.total_participants;
                    const startDate = (t: SuggestedTime) => format(parseAsUTC(t.start), 'yyyy-MM-dd');
                    const multiDay = new Set(times.map(startDate)).size > 1;
                    const renderBadge = (t: SuggestedTime) =>
                        t.is_full_match ? (
                            <Badge variant="secondary">✅ Everyone's free</Badge>
                        ) : (
                            <Badge variant="secondary">
                                ⚠️ {t.participant_count} of {total} free
                            </Badge>
                        );
                    return (
                        <>
                            <Card className="mb-6 bg-gradient-to-br from-primary/10 to-blue-500/10 border-primary/20 shadow-lg">
                                <CardHeader>
                                    <div className="flex items-center gap-2">
                                        <div className="p-2 bg-primary/20 rounded-full">
                                            <Clock className="h-6 w-6 text-primary" />
                                        </div>
                                        <div>
                                            <CardTitle>{best.is_full_match ? 'Perfect Time' : 'Best Time'}</CardTitle>
                                            <CardDescription>
                                                {best.is_full_match
                                                    ? 'When everyone can make it'
                                                    : 'When the most people can make it'}
                                            </CardDescription>
                                        </div>
                                    </div>
                                </CardHeader>
                                <CardContent>
                                    <div className="text-center py-4">
                                        <div className="text-4xl md:text-5xl font-bold text-primary mb-2">
                                            {format(parseAsUTC(best.start), 'h:mm a')}
                                            {' - '}
                                            {format(parseAsUTC(best.end), 'h:mm a')}
                                        </div>
                                        <div className="text-lg text-muted-foreground">
                                            {format(parseAsUTC(best.start), 'EEEE, MMMM d, yyyy')}
                                        </div>
                                        <div className="mt-4">{renderBadge(best)}</div>
                                    </div>
                                </CardContent>
                            </Card>

                            {backups.length > 0 && (
                                <Card className="mb-6 shadow-md">
                                    <CardHeader className="pb-2">
                                        <CardTitle className="text-lg">Backup options</CardTitle>
                                    </CardHeader>
                                    <CardContent>
                                        <ul className="divide-y">
                                            {backups.map((t) => (
                                                <li
                                                    key={`${t.start}-${t.end}`}
                                                    className="flex items-center justify-between gap-3 py-2"
                                                >
                                                    <span className="font-medium">
                                                        {multiDay && (
                                                            <span className="text-muted-foreground font-normal mr-2">
                                                                {format(parseAsUTC(t.start), 'EEE, MMM d')}
                                                            </span>
                                                        )}
                                                        {format(parseAsUTC(t.start), 'h:mm a')}
                                                        {' - '}
                                                        {format(parseAsUTC(t.end), 'h:mm a')}
                                                    </span>
                                                    {renderBadge(t)}
                                                </li>
                                            ))}
                                        </ul>
                                    </CardContent>
                                </Card>
                            )}
                        </>
                    );
                })()}

                {/* Suggested Location */}
                {results.suggested_location && (
                    <Card className="mb-6 shadow-lg">
                        <CardHeader>
                            <div className="flex items-center gap-2">
                                <div className="p-2 bg-green-500/20 rounded-full">
                                    <MapPin className="h-6 w-6 text-green-600" />
                                </div>
                                <div>
                                    <CardTitle>Fair Meeting Point</CardTitle>
                                    <CardDescription>
                                        Geographic center for everyone
                                    </CardDescription>
                                </div>
                            </div>
                        </CardHeader>
                        <CardContent>
                            <div className="text-center py-4">
                                <div className="text-3xl font-bold mb-2">
                                    {results.suggested_location.neighborhood}
                                </div>
                                <div className="text-sm text-muted-foreground">
                                    {results.suggested_location.lat.toFixed(4)}°N,{' '}
                                    {results.suggested_location.lng.toFixed(4)}°E
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                )}

                {/* Venue Recommendations */}
                {results.venue_recommendations.length > 0 && (
                    <div className="mb-6">
                        <h2 className="text-2xl font-bold mb-4 flex items-center gap-2">
                            <Utensils className="h-6 w-6" />
                            Recommended venues
                            {results.suggested_location && ` near ${results.suggested_location.neighborhood.split(',')[0].trim()}`}
                        </h2>
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {results.venue_recommendations.map((venue, index) => (
                                <Card key={index} className="shadow-md hover:shadow-lg transition-shadow flex flex-col">
                                    <CardHeader>
                                        <CardTitle className="text-lg">{venue.name}</CardTitle>
                                        <CardDescription>{venue.type}</CardDescription>
                                    </CardHeader>
                                    <CardContent className="flex flex-col gap-2 flex-1">
                                        <p className="text-sm text-muted-foreground flex-1">
                                            {venue.description}
                                        </p>

                                        {/* Rating */}
                                        {venue.rating != null && (
                                            <div className="flex items-center gap-1 text-sm">
                                                {[1, 2, 3, 4, 5].map((star) => (
                                                    <Star
                                                        key={star}
                                                        className={`h-4 w-4 ${star <= Math.round(venue.rating!)
                                                            ? 'fill-yellow-400 text-yellow-400'
                                                            : 'text-muted-foreground'
                                                            }`}
                                                    />
                                                ))}
                                                <span className="ml-1 text-muted-foreground">{venue.rating.toFixed(1)}</span>
                                            </div>
                                        )}

                                        {/* Address */}
                                        {venue.address && (
                                            <div className="flex items-start gap-1 text-sm text-muted-foreground">
                                                <MapPin className="h-4 w-4 mt-0.5 shrink-0" />
                                                <span title={venue.address}>
                                                    {venue.address.length > 50
                                                        ? venue.address.slice(0, 50).replace(/[\s,]+\S*$/, '') + '…'
                                                        : venue.address}
                                                </span>
                                            </div>
                                        )}

                                        {/* Price (when known) + Maps link */}
                                        <div className="flex items-center justify-between mt-1">
                                            <div />
                                            {venue.maps_url && (
                                                <a
                                                    href={venue.maps_url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="flex items-center gap-1 text-sm text-primary hover:underline"
                                                >
                                                    <ExternalLink className="h-3.5 w-3.5" />
                                                    Maps
                                                </a>
                                            )}
                                        </div>
                                    </CardContent>
                                </Card>
                            ))}
                        </div>
                    </div>
                )}

                {/* Participants Summary */}
                {event && (() => {
                    const coming = event.participants.filter(p => !p.declined);
                    const notComing = event.participants.filter(p => p.declined);
                    return (
                        <>
                            {coming.length > 0 && (
                                <Card className="mb-4">
                                    <CardHeader>
                                        <CardTitle className="flex items-center gap-2">
                                            <Users className="h-5 w-5" />
                                            Who's Coming ({coming.length})
                                        </CardTitle>
                                    </CardHeader>
                                    <CardContent>
                                        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                                            {coming.map((participant) => (
                                                <div
                                                    key={participant.id}
                                                    className="flex items-center gap-2 p-3 bg-muted rounded-md"
                                                >
                                                    <div className="h-8 w-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-semibold">
                                                        {participant.name.charAt(0).toUpperCase()}
                                                    </div>
                                                    <div className="flex-1 min-w-0">
                                                        <div className="font-medium truncate">
                                                            {participant.name}
                                                        </div>
                                                        <div className="text-xs text-muted-foreground truncate">
                                                            {participant.location_name}
                                                        </div>
                                                    </div>
                                                </div>
                                            ))}
                                        </div>
                                    </CardContent>
                                </Card>
                            )}

                            {notComing.length > 0 && (
                                <Card className="border-red-100 dark:border-red-900/40">
                                    <CardHeader>
                                        <CardTitle className="flex items-center gap-2 text-muted-foreground">
                                            <XCircle className="h-5 w-5 text-red-400" />
                                            Who's Not Coming ({notComing.length})
                                        </CardTitle>
                                    </CardHeader>
                                    <CardContent>
                                        <div className="flex flex-wrap gap-2">
                                            {notComing.map((participant) => (
                                                <div
                                                    key={participant.id}
                                                    className="flex items-center gap-2 px-3 py-2 bg-red-50 dark:bg-red-950/20 border border-red-100 dark:border-red-900/40 rounded-md"
                                                >
                                                    <div className="h-6 w-6 rounded-full bg-red-100 dark:bg-red-900/40 flex items-center justify-center text-red-500 text-xs font-semibold">
                                                        {participant.name.charAt(0).toUpperCase()}
                                                    </div>
                                                    <span className="text-sm text-muted-foreground">{participant.name}</span>
                                                </div>
                                            ))}
                                        </div>
                                    </CardContent>
                                </Card>
                            )}
                        </>
                    );
                })()}

                {/* Call to Action */}
                <div className="mt-8 text-center">
                    <Button size="lg" onClick={handleShare} className="shadow-lg">
                        <Share2 className="mr-2 h-4 w-4" />
                        {copied ? 'Link copied!' : 'Invite More People'}
                    </Button>
                </div>
            </div>
        </div>
    );
}
