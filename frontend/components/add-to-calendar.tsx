'use client';

import { useState } from 'react';
import { CalendarPlus, Download, ExternalLink } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import {
    CalendarEventInput,
    downloadIcs,
    googleCalendarUrl,
    outlookCalendarUrl,
} from '@/lib/calendar';

const itemClass =
    'flex w-full items-center justify-between gap-2 rounded-sm px-2 py-2 text-sm text-left transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:bg-accent';

export function AddToCalendar(props: CalendarEventInput) {
    const [open, setOpen] = useState(false);

    const openUrl = (url: string) => {
        window.open(url, '_blank', 'noopener,noreferrer');
        setOpen(false);
    };

    return (
        <Popover open={open} onOpenChange={setOpen}>
            <PopoverTrigger asChild>
                <Button variant="outline" size="sm">
                    <CalendarPlus className="mr-2 h-4 w-4" />
                    Add to calendar
                </Button>
            </PopoverTrigger>
            <PopoverContent align="start" className="w-60 p-1">
                <button type="button" className={itemClass} onClick={() => openUrl(googleCalendarUrl(props))}>
                    Google Calendar
                    <ExternalLink className="h-3.5 w-3.5 text-muted-foreground" />
                </button>
                <button type="button" className={itemClass} onClick={() => openUrl(outlookCalendarUrl(props))}>
                    Outlook
                    <ExternalLink className="h-3.5 w-3.5 text-muted-foreground" />
                </button>
                <button
                    type="button"
                    className={itemClass}
                    onClick={() => {
                        downloadIcs(props);
                        setOpen(false);
                    }}
                >
                    Apple / other (.ics)
                    <Download className="h-3.5 w-3.5 text-muted-foreground" />
                </button>
            </PopoverContent>
        </Popover>
    );
}

export default AddToCalendar;
