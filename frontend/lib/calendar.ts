import { parseAsUTC } from '@/lib/date-utils';

export interface CalendarEventInput {
    title: string;
    /** Server naive-UTC string (e.g. "2026-12-06T13:30:00") or a Date */
    start: string | Date;
    end: string | Date;
    location?: string;
    description?: string;
    url?: string;
}

const toDate = (v: string | Date): Date => (typeof v === 'string' ? parseAsUTC(v) : v);

const pad = (n: number) => String(n).padStart(2, '0');

/** YYYYMMDDTHHMMSSZ in UTC */
function formatUtc(d: Date): string {
    return (
        `${d.getUTCFullYear()}${pad(d.getUTCMonth() + 1)}${pad(d.getUTCDate())}` +
        `T${pad(d.getUTCHours())}${pad(d.getUTCMinutes())}${pad(d.getUTCSeconds())}Z`
    );
}

function escapeText(s: string): string {
    return s
        .replace(/\\/g, '\\\\')
        .replace(/;/g, '\\;')
        .replace(/,/g, '\\,')
        .replace(/\r\n|\r|\n/g, '\\n');
}

/** Fold a content line at 75 octets (UTF-8), continuation lines start with a space. */
function foldLine(line: string): string {
    const encoder = new TextEncoder();
    if (encoder.encode(line).length <= 75) return line;
    const parts: string[] = [];
    let current = '';
    let currentBytes = 0;
    let limit = 75;
    for (const ch of Array.from(line)) {
        const len = encoder.encode(ch).length;
        if (currentBytes + len > limit) {
            parts.push(current);
            current = '';
            currentBytes = 0;
            limit = 74; // leading space counts as one octet
        }
        current += ch;
        currentBytes += len;
    }
    if (current) parts.push(current);
    return parts.join('\r\n ');
}

function randomId(): string {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
        return crypto.randomUUID();
    }
    return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
}

function fullDescription(input: CalendarEventInput): string {
    return [input.description, input.url].filter(Boolean).join('\n\n');
}

export function buildIcs(input: CalendarEventInput): string {
    const start = toDate(input.start);
    const end = toDate(input.end);
    const lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//MeetUpIO//Add to Calendar//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        'BEGIN:VEVENT',
        `UID:${randomId()}@meetupio`,
        `DTSTAMP:${formatUtc(new Date())}`,
        `DTSTART:${formatUtc(start)}`,
        `DTEND:${formatUtc(end)}`,
        `SUMMARY:${escapeText(input.title)}`,
    ];
    if (input.location) lines.push(`LOCATION:${escapeText(input.location)}`);
    const desc = fullDescription(input);
    if (desc) lines.push(`DESCRIPTION:${escapeText(desc)}`);
    if (input.url) lines.push(`URL:${input.url}`);
    lines.push('END:VEVENT', 'END:VCALENDAR');
    return lines.map(foldLine).join('\r\n') + '\r\n';
}

function slugify(s: string): string {
    return (
        s
            .toLowerCase()
            .normalize('NFKD')
            .replace(/[^a-z0-9]+/g, '-')
            .replace(/^-+|-+$/g, '')
            .slice(0, 60) || 'event'
    );
}

export function downloadIcs(input: CalendarEventInput, filename?: string): void {
    const blob = new Blob([buildIcs(input)], { type: 'text/calendar;charset=utf-8' });
    const href = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = href;
    a.download = filename || `${slugify(input.title)}.ics`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(href), 1000);
}

export function googleCalendarUrl(input: CalendarEventInput): string {
    const params = new URLSearchParams({
        action: 'TEMPLATE',
        text: input.title,
        dates: `${formatUtc(toDate(input.start))}/${formatUtc(toDate(input.end))}`,
    });
    const details = fullDescription(input);
    if (details) params.set('details', details);
    if (input.location) params.set('location', input.location);
    return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

export function outlookCalendarUrl(input: CalendarEventInput): string {
    const params = new URLSearchParams({
        path: '/calendar/action/compose',
        rru: 'addevent',
        subject: input.title,
        startdt: toDate(input.start).toISOString(),
        enddt: toDate(input.end).toISOString(),
    });
    const body = fullDescription(input);
    if (body) params.set('body', body);
    if (input.location) params.set('location', input.location);
    return `https://outlook.live.com/calendar/0/deeplink/compose?${params.toString()}`;
}
