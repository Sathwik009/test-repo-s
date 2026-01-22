import { Component, OnInit, OnDestroy } from '@angular/core';
import { Router } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatButtonModule } from '@angular/material/button';
import { CommonModule } from '@angular/common';
import { TitleService } from '../../shared/Services/title.service';
import { LoaderComponent } from '../../shared/Components/loader/loader.component';
import { CommonService } from '../../shared/Services/common.service';
import { HierarchyStateService } from '../../shared/Services/hierarchy-state.service';
import { MapComponent } from '../map/map.component';
import { Subscription } from 'rxjs';
import { Menu, SubMenu } from '../../menu.enum';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, MatCardModule, MatIconModule, MatTooltipModule, LoaderComponent, MatButtonModule, MapComponent],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss'
})
export class DashboardComponent implements OnInit, OnDestroy {
  constructor(
    private titleService: TitleService,
    private commonService: CommonService,
    private router: Router,
    private hierarchyState: HierarchyStateService
  ) { }
  private subscriptions = new Subscription();
  locations: any[] = [];
  loading = true;
  currentView: 'card' | 'map' = 'card';

  ngOnInit(): void {
    this.titleService.updateTitle('DASHBOARD');
    // Clear any location filter set by dashboard navigation when showing dashboard
    localStorage.removeItem('dashboard_location_name');
    this.loadData();
  }

  navigateToBuildings(loc: any, param?: any): void {
    if (!loc || !loc.name) return;
    // Store selected location name for Buildings page to pick up as a filter
    this.titleService.setLoc(loc.name);
    localStorage.setItem('dashboard_location_name', loc.name);

    // Clear hierarchy state so we start with a fresh tree for this location
    this.hierarchyState.clear();

    if (param == 'devices') {
      this.router.navigate([Menu.Device_Management + '/' + SubMenu.Devices]);
    } else if (param == 'racks') {
      this.router.navigate([Menu.Rack_Management + '/' + SubMenu.Racks]);
    } else if (param == 'device_type') {
      this.router.navigate([Menu.Device_Management + '/' + SubMenu.DeviceTypes]);
    } else {
      this.router.navigate([Menu.Organization + '/' + SubMenu.Buildings]);
    }
  }

  navigateToAllBuildings(): void {
    // Clear dashboard location filter to show ALL buildings
    localStorage.removeItem('dashboard_location_name');
    this.hierarchyState.clear();
    this.router.navigate([Menu.Organization + '/' + SubMenu.All_Buildings]);
  }

  loadData(): void {
    try {
      this.loading = true;
      this.subscriptions.add(
        this.commonService.summary().subscribe({
          next: (res: any) => {
            try {
              this.locations = res?.results;
              this.calculateGlobalStats();
            } catch (innerErr) {
              console.error('Error processing result:', innerErr);
            } finally {
              this.loading = false;
            }
          },
          error: (err: any) => {
            console.error('API error:', err);
            this.loading = false;
          }
        })
      );

    } catch (outerErr) {
      console.error('Unexpected error:', outerErr);
      this.loading = false;
    }
  }

  // Global stats for "All Buildings" card
  globalStats: any = null;

  calculateGlobalStats(): void {
    if (!this.locations || this.locations.length === 0) {
      this.globalStats = null;
      return;
    }

    const stats = {
      name: 'All Locations',
      total_buildings: 0,
      total_devices: 0,
      total_racks: 0,
      total_datacenters: 0,
      active_devices: 0,
      inactive_devices: 0,
      available_racks: 0,
      total_rack_units: 0,
      used_rack_units: 0,
      available_rack_units: 0,
      utilization_percent: 0
    };

    this.locations.forEach(loc => {
      stats.total_buildings += (loc.total_buildings || 0);
      stats.total_devices += (loc.total_devices || 0);
      stats.total_racks += (loc.total_racks || 0);
      stats.total_datacenters += (loc.total_datacenters || 0);
      stats.active_devices += (loc.active_devices || 0);
      stats.inactive_devices += (loc.inactive_devices || 0);
      stats.available_racks += (loc.available_racks || 0);
      stats.total_rack_units += (loc.total_rack_units || 0);
      stats.used_rack_units += (loc.used_rack_units || 0);
      stats.available_rack_units += (loc.available_rack_units || 0);
    });

    // Calculate aggregated utilization
    if (stats.total_rack_units > 0) {
      stats.utilization_percent = Math.round((stats.used_rack_units / stats.total_rack_units) * 100 * 10) / 10;
    }

    this.globalStats = stats;
  }

  getDevicesPerRack(loc: any): string {
    if (!loc.total_racks || loc.total_racks === 0) return '0';
    const avg = loc.total_devices / loc.total_racks;
    return avg.toFixed(1);
  }

  getGlobalDevicesPerRack(): string {
    if (!this.globalStats || !this.globalStats.total_racks || this.globalStats.total_racks === 0) return '0';
    const avg = this.globalStats.total_devices / this.globalStats.total_racks;
    return avg.toFixed(1);
  }

  // Location banner images mapping
  private locationImages: { [key: string]: string } = {
    'chennai': 'assets/images/datacenter-banner.png',
    'hyderabad-dc1': 'assets/images/datacenter-banner.png',
    'hyderabad': 'assets/images/datacenter-banner.png',
    'mumbai': 'assets/images/datacenter-banner.png',
    'delhi': 'assets/images/datacenter-banner.png',
    'bangalore': 'assets/images/datacenter-banner.png',
  };

  // Default datacenter image for locations not in the mapping
  private defaultImage = 'assets/images/datacenter-banner.png';

  getLocationImage(locationName: string): string {
    const key = locationName?.toLowerCase().trim();
    return this.locationImages[key] || this.defaultImage;
  }

  switchToCardView(): void {
    this.currentView = 'card';
  }

  switchToMapView(): void {
    this.currentView = 'map';
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }
}
