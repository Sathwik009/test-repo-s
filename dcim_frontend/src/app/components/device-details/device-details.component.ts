import { Component, OnDestroy, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { DynamicRackComponent } from '../../shared/Components/dynamic-rack/dynamic-rack.component';
import { TitleService } from '../../shared/Services/title.service';
import { Router, ActivatedRoute, RouterModule } from '@angular/router';
import { Menu, SubMenu } from '../../menu.enum';
import { Subscription } from 'rxjs';
import { ListService } from '../../services/list.service';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

@Component({
  selector: 'app-device-details',
  standalone: true,
  imports: [CommonModule, DynamicRackComponent, RouterModule, MatButtonModule, MatIconModule],
  templateUrl: './device-details.component.html',
  styleUrl: './device-details.component.scss'
})
export class DeviceDetailsComponent implements OnInit, OnDestroy {
  device: any = null;
  occupiedDevices: Array<{ start: number; height: number; label?: string; color?: string }> = [];
  loading = false;
  private subscriptions = new Subscription();

  constructor(
    private router: Router,
    private route: ActivatedRoute,
    private titleService: TitleService,
    private listService: ListService
  ) { }

  ngOnInit(): void {
    const deviceName = this.route.snapshot.paramMap.get('deviceID');
    if (deviceName) {
      this.fetchDeviceDetails(deviceName);
    } else {
      this.router.navigate([`${Menu.Device_Management}/${SubMenu.Devices}`]);
    }
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  fetchDeviceDetails(deviceName: string) {
    this.loading = true;
    const sub = this.listService.getDeviceDetails(deviceName).subscribe({
      next: (res: any) => {
        const data = res?.data;
        this.device = this.mapDeviceDetails(data, deviceName, res.image_base_url);
        // Build occupied devices from the devices array (all devices in the same rack)
        // Pass current device name and image base url
        this.occupiedDevices = this.buildOccupiedDevices(data?.devices || [], deviceName, res.image_base_url);
        if (this.device?.device_name) {
          this.titleService.updateTitle(`Device: ${this.device.device_name}`);
        }
        this.loading = false;
      },
      error: (err: any) => {
        console.error('Error fetching device details:', err);
        this.loading = false;
      }
    });

    this.subscriptions.add(sub);
  }

  private mapDeviceDetails(data: any, fallbackName: string, imageBaseUrl: string = '/images/') {
    if (!data) return null;

    // Build location string from components
    const locationParts = [
      data.building?.name,
      data.wing?.name,
      data.floor?.name
    ].filter(Boolean);
    const location = locationParts.length > 0 ? locationParts.join(', ') : data.location?.name || '';

    // Format height
    const height = data.device_type?.height ? `${data.device_type.height}U` : null;

    // Format dates
    const formatDate = (date: any) => {
      if (!date) return null;
      if (typeof date === 'string') return date.split('T')[0]; // Extract date part from ISO string
      return date;
    };



    return {
      device_name: data.name || fallbackName,
      ip_address: data.ip || null,
      status: data.status || 'Unknown',
      location: location,
      building: data.building?.name || null,
      wing: data.wing?.name || null,
      floor: data.floor?.name || null,
      data_center: data.datacenter?.name || null,
      room: null, // Not available in API response
      rack: data.rack?.name || null,
      rack_slot: data.position || null,
      role: null, // Not available in API response
      po_number: data.po_number || null,
      manufacturer: data.make?.name || null,
      device_type: data.device_type?.name || null,
      model: data.device_type?.model?.name || null,
      height: height,
      serial_number: data.serial_no || null,
      asset_tag: null, // Not available in API response
      created_date: formatDate(data.created_at),
      last_updated: formatDate(data.last_updated),
      asset_owner: data.application?.asset_owner?.name || null,
      warranty_start_date: formatDate(data.warranty?.start_date),
      warranty_end_date: formatDate(data.warranty?.end_date),
      amc_start_date: formatDate(data.amc?.start_date),
      amc_end_date: formatDate(data.amc?.end_date),
      asset_user: data.asset_user || null,
      comments: data.description || null,
      rack_height: data.rack?.height || 42, // Default to 42U if not available
      front_image_url: data.front_image || null,
      rear_image_url: data.rear_image || null,
    };
  }

  private buildOccupiedDevices(devices: any[] = [], currentDeviceName: string = '', imageBaseUrl: string = '') {
    return devices
      .filter(d => d && (d.position !== undefined && d.position !== null))
      .map(d => {
        const isCurrentDevice = d.name && currentDeviceName &&
          d.name.toLowerCase() === currentDeviceName.toLowerCase();

        // Current device gets highlighted (not dimmed), others get dimmed
        // Show images for all devices if available
        return {
          start: Number(d.position) || 1,
          height: Number(d.space_required) || 1,
          label: d.name,
          status: d.status || 'unknown',
          dimmed: !isCurrentDevice,
          frontImage: isCurrentDevice
            ? this.device?.front_image_url
            : (d.front_image || null),
          rearImage: isCurrentDevice
            ? this.device?.rear_image_url
            : (d.rear_image || null)
        };
      });
  }

  getRackUnits(): number {
    return this.device?.rack_height || 42;
  }

  getStatusBadgeClass(): string {
    const status = this.device?.status;
    if (!status) return 'status-default';

    const normalizedStatus = status.toLowerCase().trim();

    if (['active', 'online', 'running', 'enabled', 'up', 'connected'].includes(normalizedStatus)) {
      return 'status-active';
    }

    if (['passive', 'maintenance', 'planned', 'pending', 'standby', 'idle'].includes(normalizedStatus)) {
      return 'status-passive';
    }

    if (['disabled', 'inactive', 'offline', 'down', 'disconnected', 'error', 'failed'].includes(normalizedStatus)) {
      return 'status-disabled';
    }

    return 'status-default';
  }

  /** Build occupied array for RackViewComponent based on device rack slot and height */
  getOccupied() {
    // The occupiedDevices already contains all devices in the rack including the current one
    return this.occupiedDevices;
  }

  onDeviceClick(event: any) {
    // Empty slot → Add Device page
    if (event.empty) {
      return;
    }

    // Occupied → navigate to device details
    const deviceName = event.label;
    this.router.navigate([`${Menu.Device_Management}/${SubMenu.Devices}`, deviceName]);
  }
}