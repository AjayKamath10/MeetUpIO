import { describe, expect, it } from 'vitest';
import { buildIcs, googleCalendarUrl, outlookCalendarUrl } from '@/lib/calendar';

const input = {
    title: 'Dinner, with; friends',
    start: '2026-12-06T13:30:00',
    end: '2026-12-06T15:00:00',
    location: 'Toit Brewpub',
    url: 'https://meetup.example/e/abc',
};

describe('buildIcs', () => {
    const ics = buildIcs(input);

    it('is a valid VCALENDAR with CRLF line endings', () => {
        expect(ics.startsWith('BEGIN:VCALENDAR')).toBe(true);
        expect(ics).toContain('BEGIN:VEVENT');
        expect(ics).toContain('END:VCALENDAR');
        expect(ics).toContain('\r\n');
    });

    it('writes UTC times and escapes text', () => {
        expect(ics).toContain('DTSTART:20261206T133000Z');
        expect(ics).toContain('DTEND:20261206T150000Z');
        expect(ics).toContain(String.raw`SUMMARY:Dinner\, with\; friends`);
    });

    it('folds lines to at most 75 bytes', () => {
        const long = buildIcs({ ...input, description: 'x'.repeat(300) });
        for (const line of long.split('\r\n')) {
            expect(new TextEncoder().encode(line).length).toBeLessThanOrEqual(75);
        }
    });
});

describe('calendar links', () => {
    it('google link has title and utc dates', () => {
        const g = googleCalendarUrl(input);
        expect(g).toContain('calendar.google.com');
        expect(g).toContain('20261206T133000Z');
    });

    it('outlook link points at outlook', () => {
        expect(outlookCalendarUrl(input)).toContain('outlook');
    });
});
