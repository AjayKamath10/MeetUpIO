'use client';

import { useEffect, useState } from 'react';
import { Check, Copy, Link2, Mail, MessageCircle, Send, Share2, Smartphone } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { buildInviteMessage, emailUrl, smsUrl, telegramUrl, whatsappUrl } from '@/lib/share';

const itemClass =
    'flex w-full items-center gap-2 rounded-sm px-2 py-2 text-sm text-left transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:bg-accent';

export function ShareInvite({
    slug,
    title,
    windowStart,
    windowEnd,
    variant = 'outline',
    size = 'sm',
    label = 'Share',
}: {
    slug: string;
    title: string;
    windowStart?: string;
    windowEnd?: string;
    variant?: 'outline' | 'default';
    size?: 'sm' | 'lg';
    label?: string;
}) {
    const [open, setOpen] = useState(false);
    const [copied, setCopied] = useState<'link' | 'message' | null>(null);
    const [canNativeShare, setCanNativeShare] = useState(false);

    useEffect(() => {
        setCanNativeShare(typeof navigator !== 'undefined' && !!navigator.share);
    }, []);

    const url = () => `${window.location.origin}/e/${slug}`;
    const message = () => buildInviteMessage({ title, url: url(), windowStart, windowEnd });

    const copy = async (what: 'link' | 'message') => {
        try {
            await navigator.clipboard.writeText(what === 'link' ? url() : message());
            setCopied(what);
            setTimeout(() => setCopied(null), 2000);
        } catch {
            // Clipboard blocked (insecure context / permissions) - nothing useful to do.
        }
    };

    const openExternal = (href: string) => {
        window.open(href, '_blank', 'noopener,noreferrer');
        setOpen(false);
    };

    const nativeShare = async () => {
        try {
            await navigator.share({ title, text: message(), url: url() });
        } catch {
            // User cancelled.
        }
        setOpen(false);
    };

    return (
        <Popover open={open} onOpenChange={setOpen}>
            <PopoverTrigger asChild>
                <Button variant={variant} size={size}>
                    <Share2 className="mr-2 h-4 w-4" />
                    {label}
                </Button>
            </PopoverTrigger>
            <PopoverContent align="end" className="w-64 p-1">
                {canNativeShare && (
                    <button type="button" className={itemClass} onClick={nativeShare}>
                        <Smartphone className="h-4 w-4" />
                        Share via...
                    </button>
                )}
                <button type="button" className={itemClass} onClick={() => openExternal(whatsappUrl(message()))}>
                    <MessageCircle className="h-4 w-4" />
                    WhatsApp
                </button>
                <button type="button" className={itemClass} onClick={() => openExternal(telegramUrl(message(), url()))}>
                    <Send className="h-4 w-4" />
                    Telegram
                </button>
                <button type="button" className={itemClass} onClick={() => openExternal(smsUrl(message()))}>
                    <Smartphone className="h-4 w-4" />
                    SMS
                </button>
                <button type="button" className={itemClass} onClick={() => openExternal(emailUrl(title, message()))}>
                    <Mail className="h-4 w-4" />
                    Email
                </button>
                <div className="my-1 h-px bg-border" />
                <button type="button" className={itemClass} onClick={() => copy('message')}>
                    {copied === 'message' ? <Check className="h-4 w-4 text-green-600" /> : <Copy className="h-4 w-4" />}
                    {copied === 'message' ? 'Invite text copied!' : 'Copy invite message'}
                </button>
                <button type="button" className={itemClass} onClick={() => copy('link')}>
                    {copied === 'link' ? <Check className="h-4 w-4 text-green-600" /> : <Link2 className="h-4 w-4" />}
                    {copied === 'link' ? 'Link copied!' : 'Copy link'}
                </button>
            </PopoverContent>
        </Popover>
    );
}
