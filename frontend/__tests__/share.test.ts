import { describe, expect, it } from 'vitest';
import { buildInviteMessage, emailUrl, smsUrl, telegramUrl, whatsappUrl } from '@/lib/share';

const url = 'https://meetup.example/e/abc12345';

describe('buildInviteMessage', () => {
    it('includes title, link and a date range', () => {
        const msg = buildInviteMessage({
            title: 'Dinner',
            url,
            windowStart: '2026-12-06T00:00:00',
            windowEnd: '2026-12-08T00:00:00',
        });
        expect(msg).toContain("You're invited: Dinner");
        expect(msg).toContain('Between ');
        expect(msg.trim().endsWith(url)).toBe(true);
    });

    it('uses single-date wording when window is one day', () => {
        const msg = buildInviteMessage({
            title: 'Coffee',
            url,
            windowStart: '2026-12-06T10:00:00',
            windowEnd: '2026-12-06T10:30:00',
        });
        expect(msg).toContain('Around ');
        expect(msg).not.toContain('Between ');
    });

    it('omits date line when no window given', () => {
        const msg = buildInviteMessage({ title: 'Hang', url });
        expect(msg.split('\n')).toHaveLength(3);
    });
});

describe('share urls', () => {
    const msg = 'Hi & welcome?\n' + url;

    it('encodes message for whatsapp', () => {
        expect(whatsappUrl(msg)).toBe(`https://wa.me/?text=${encodeURIComponent(msg)}`);
        expect(whatsappUrl(msg)).not.toContain('\n');
    });

    it('telegram carries both url and text', () => {
        const t = telegramUrl(msg, url);
        expect(t).toContain(`url=${encodeURIComponent(url)}`);
        expect(t).toContain(`text=${encodeURIComponent(msg)}`);
    });

    it('sms and email are encoded', () => {
        expect(smsUrl(msg)).toContain(encodeURIComponent('&'));
        const mail = emailUrl('A & B', msg);
        expect(mail.startsWith('mailto:?subject=')).toBe(true);
        expect(mail).toContain(encodeURIComponent('Invite: A & B'));
    });
});
