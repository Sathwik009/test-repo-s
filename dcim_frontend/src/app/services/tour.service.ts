
import { Injectable } from '@angular/core';
import { Router, NavigationEnd } from '@angular/router';
import { driver, DriveStep } from 'driver.js';
import { filter, first } from 'rxjs/operators';

@Injectable({
    providedIn: 'root'
})
export class TourService {
    private readonly TOUR_KEY = 'has_seen_tour';
    private readonly TOUR_IN_PROGRESS_KEY = 'tour_in_progress';
    private driverObj: any;
    private isTourActive = false;

    constructor(private router: Router) { }

    public startTour(forceStart: boolean = false): void {
        const currentUrl = this.router.url;

        if (forceStart) {
            localStorage.setItem(this.TOUR_IN_PROGRESS_KEY, 'true');
            this.router.navigate(['/dashboard']).then(() => {
                setTimeout(() => this.initiateDriver(), 500);
            });
            return;
        }

        this.initiateDriver();
    }

    private initiateDriver(): void {
        const currentUrl = this.router.url;
        let steps: DriveStep[] = [];

        if (currentUrl.includes('/login')) {
            steps = this.getLoginSteps();
        } else if (currentUrl.includes('/dashboard')) {
            steps = this.getDashboardSteps();
        } else if (currentUrl.includes('/hierarchy') || currentUrl.includes('/Organization/')) {
            steps = this.getHierarchySteps();
        } else if (currentUrl.includes('/StockRoom/Devices') || currentUrl.includes('/device-details')) {
            if (currentUrl.match(/\/StockRoom\/Devices\/.+/)) {
                // Device Details (End of tour)
                steps = this.getDeviceDetailsSteps();
            } else {
                // Stock Room List
                steps = this.getStockRoomSteps();
            }
        } else if (currentUrl.includes('/ServerFarm/Racks') || currentUrl.includes('/rack-details')) {
            // We need to distinguish Rack List vs Rack Details
            // Rack List: /ServerFarm/Racks (exact or with query params)
            // Rack Details: /ServerFarm/Racks/:id
            // A simple heuristic: if it has a number or ID segment at the end, it's details.
            // But simpler: The Rack List usually doesn't have an ID.
            if (currentUrl.match(/\/ServerFarm\/Racks\/.+/)) {
                steps = this.getRackDetailsSteps();
            } else {
                steps = this.getRackListSteps();
            }
        } else {
            steps = this.getDashboardSteps();
        }

        this.driverObj = driver({
            showProgress: true,
            animate: true,
            allowClose: false,
            doneBtnText: 'Done',
            nextBtnText: 'Next',
            prevBtnText: 'Previous',
            steps: steps,
            onDestroyed: () => {
                this.isTourActive = false;
                if (currentUrl.match(/\/StockRoom\/Devices\/.+/)) {
                    this.markTourAsSeen();
                    localStorage.removeItem(this.TOUR_IN_PROGRESS_KEY);
                } else if (currentUrl.includes('/login')) {
                    localStorage.setItem(this.TOUR_IN_PROGRESS_KEY, 'true');
                } else {
                    this.markTourAsSeen();
                }
            },
        });

        this.driverObj.drive();
        this.isTourActive = true;
    }


    public checkAndStartTour(): void {
        const shouldResume = localStorage.getItem(this.TOUR_IN_PROGRESS_KEY) === 'true';
        const isFirstTime = !this.hasSeenTour();

        if (isFirstTime || shouldResume) {
            setTimeout(() => {
                this.startTour(false);
            }, 1000);
        }
    }

    // --- Step Definitions ---

    private getLoginSteps(): DriveStep[] {
        return [
            {
                element: '.login-container',
                popover: { title: 'Welcome to DCIM', description: 'Experience a smarter way to manage your infrastructure.', side: 'top' }
            },
            {
                element: 'form',
                popover: { title: 'Secure Access', description: 'Log in to unlock powerful insights.', side: 'bottom' }
            },
            {
                element: 'button[type="submit"]',
                popover: {
                    title: 'Start Your Journey',
                    description: 'Click Login to enter the Dashboard. The tour will continue automatically.',
                    side: 'top',
                    onNextClick: () => {
                        this.driverObj.destroy();
                        return false;
                    }
                }
            }
        ];
    }

    private getDashboardSteps(): DriveStep[] {
        return [
            {
                element: '.sidebar',
                popover: { title: 'Global Navigation', description: 'Access all modules from this sidebar.', side: 'right', align: 'start' }
            },
            {
                element: '.location-card',
                popover: { title: 'Operational Insights', description: 'Real-time capacity and health stats.', side: 'bottom', align: 'start' }
            },
            {
                element: '.grid .location-card:nth-child(2)',
                popover: {
                    title: 'Explore Hierarchy',
                    description: 'We will now drill down into your asset topology.',
                    side: 'top',
                    nextBtnText: 'Go to Hierarchy',
                    onNextClick: () => {
                        this.router.navigate(['/hierarchy']);
                        this.waitForRoute('/hierarchy').then(() => this.continueTour());
                        return false;
                    }
                }
            }
        ];
    }

    private getHierarchySteps(): DriveStep[] {
        return [
            {
                element: '.tree-sidebar',
                popover: {
                    title: 'Visual Topology',
                    description: 'Navigate your physical infrastructure tree.',
                    side: 'right',
                    align: 'start',
                    onNextClick: () => {
                        // Attempt to select a node to populate overview
                        const nodes = Array.from(document.querySelectorAll('.node-content'));
                        // Prefer a 'Rack' if visible, else just the first one
                        const targetNode = nodes.find(n => n.textContent?.toLowerCase().includes('rack')) || nodes[0];

                        if (targetNode) {
                            (targetNode as HTMLElement).click();
                            // Delay to allow Overview tap to load/render
                            setTimeout(() => {
                                this.driverObj.moveNext();
                            }, 800);
                        } else {
                            this.driverObj.moveNext();
                        }
                        return false; // Prevent default immediate move
                    }
                }
            },
            {
                element: '.tab-content',
                popover: {
                    title: 'Item Overview',
                    description: 'View detailed stats for the selected asset here.',
                    side: 'left',
                    align: 'start',
                    nextBtnText: 'Go to Stock Room',
                    onNextClick: () => {
                        this.router.navigate(['/StockRoom/Devices']);
                        this.waitForRoute('/StockRoom/Devices').then(() => this.continueTour());
                        return false;
                    }
                }
            }
        ];
    }

    private getStockRoomSteps(): DriveStep[] {
        return [
            {
                element: 'thead', // Target header for better positioning
                popover: { title: 'Master Inventory', description: 'Search and filter every device in your system.', side: 'bottom' }
            },
            {
                element: 'thead', // Keep anchoring top to ensure button is visible
                popover: {
                    title: 'Next: Rack Management',
                    description: 'Now, let\'s see how to manage Racks.',
                    side: 'bottom',
                    nextBtnText: 'Go to Racks',
                    onNextClick: () => {
                        this.router.navigate(['/ServerFarm/Racks']);
                        this.waitForRoute('/ServerFarm/Racks').then(() => this.continueTour());
                        return false;
                    }
                }
            }
        ];
    }

    private getRackListSteps(): DriveStep[] {
        return [
            {
                element: 'thead', // Target header row for better positioning
                popover: { title: 'Rack Registry', description: 'List of all racks with their capacity status.', side: 'bottom' }
            },
            {
                element: 'tbody tr:first-child',
                popover: {
                    title: 'Inspect Rack',
                    description: 'Click to view the visual layout of this rack.',
                    side: 'top',
                    nextBtnText: 'Open Rack',
                    onNextClick: () => {
                        // Find the first row
                        const rows = document.querySelectorAll('tbody tr');
                        if (rows.length > 0) {
                            const firstRow = rows[0] as HTMLElement;

                            // The click listener is on a span with class .clickable-cell
                            const clickableCell = firstRow.querySelector('.clickable-cell') as HTMLElement;

                            if (clickableCell) {
                                clickableCell.click();
                            } else {
                                // Fallback: try clicking the row, though it might not work if table doesn't support it
                                firstRow.click();
                            }

                            this.waitForRoute('/ServerFarm/Racks/').then(() => this.continueTour());
                        } else {
                            alert('No racks found in list to open.');
                            this.driverObj.destroy();
                        }
                        return false;
                    }
                }
            }
        ]
    }

    private getRackDetailsSteps(): DriveStep[] {
        return [
            {
                element: '.details-header',
                popover: { title: 'Rack Configuration', description: 'Power and capacity limits.', side: 'bottom' }
            },
            {
                element: '.rack-views-container',
                popover: { title: 'Visual Elevations', description: 'Interactive front/back views.', side: 'left' }
            },
            {
                element: '.device-block',
                popover: {
                    title: 'Device Drill-down',
                    description: 'Select a device to view its full lifecycle details.',
                    side: 'right',
                    nextBtnText: 'View Device',
                    onNextClick: () => {
                        const deviceBlock = document.querySelector('.device-block');
                        if (deviceBlock) {
                            (deviceBlock as HTMLElement).click();
                            this.waitForRoute('/StockRoom/Devices/').then(() => this.continueTour());
                        } else {
                            alert('No device found in this rack.');
                            this.driverObj.destroy();
                        }
                        return false;
                    }
                }
            }
        ];
    }

    private getDeviceDetailsSteps(): DriveStep[] {
        return [
            {
                element: '.details-header',
                popover: { title: 'Asset Lifecycle', description: 'Manage asset tags and status.', side: 'bottom' }
            },
            {
                element: '.specs-section',
                popover: { title: 'Technical Specs', description: 'Hardware details and images.', side: 'right' }
            },
            {
                element: '.details-header',
                popover: {
                    title: 'Tour Complete',
                    description: 'You are now ready to use DCIM. Enjoy!',
                    side: 'bottom',
                    doneBtnText: 'Finish'
                }
            }
        ];
    }

    // --- Helpers ---

    private continueTour() {
        setTimeout(() => {
            if (this.driverObj) {
                this.driverObj.destroy();
            }
            setTimeout(() => this.initiateDriver(), 800);
        }, 500);
    }

    private waitForRoute(urlPart: string): Promise<void> {
        return new Promise(resolve => {
            if (this.router.url.includes(urlPart)) {
                resolve();
                return;
            }
            this.router.events.pipe(
                filter(event => event instanceof NavigationEnd),
                filter((event: any) => event.urlAfterRedirects.includes(urlPart)),
                first()
            ).subscribe(() => resolve());
        });
    }

    private hasSeenTour(): boolean {
        return !!localStorage.getItem(this.TOUR_KEY);
    }

    private markTourAsSeen(): void {
        localStorage.setItem(this.TOUR_KEY, 'true');
    }
}
