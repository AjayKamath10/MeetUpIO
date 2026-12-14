import { format } from 'date-fns';
import { parseAsUTC } from '@/lib/date-utils';

export interface InviteInput {
    title: string;
    url: string;
    /** Server naive-UTC strings, used to mention the date range */
    windowStart?: string;
    windowEnd?: string;
}

/** Friendly invite text, ready to paste into any chat app. */
export function buildInviteMessage({ title, url, windowStart, windowEnd }: InviteInput): string {
    const lines = [`You're invited: ${title}`];
    if (windowStart && windowEnd) {
        const s = parseAsUTC(windowStart);
        const e = parseAsUTC(windowEnd);
        const sameDay = format(s, 'yyyy-MM-dd') === format(e, 'yyyy-MM-dd');
        lines.push(
            sameDay
                ? `Around ${format(s, 'EEE, MMM d')}`
                : `Between ${format(s, 'MMM d')} and ${format(e, 'MMM d')}`
        );
    }
    lines.push('Tap your free times and where you are coming from - we will find the fair spot:');
    lines.push(url);
    return lines.join('\n');
}

export const whatsappUrl = (message: string) =>
    `https://wa.me/?text=${encodeURIComponent(message)}`;

export const telegramUrl = (message: string, url: string) =>
    `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(message)}`;

export const smsUrl = (message: string) => `sms:?&body=${encodeURIComponent(message)}`;

export const emailUrl = (title: string, message: string) =>
    `mailto:?subject=${encodeURIComponent(`Invite: ${title}`)}&body=${encodeURIComponent(message)}`;
