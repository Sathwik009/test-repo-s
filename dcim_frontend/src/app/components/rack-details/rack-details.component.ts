import { Component, OnDestroy, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TitleService } from '../../shared/Services/title.service';
import { DynamicRackComponent } from '../../shared/Components/dynamic-rack/dynamic-rack.component';
import { Router, ActivatedRoute, RouterModule } from '@angular/router';
import { Menu, SubMenu } from '../../menu.enum';
import { Subscription } from 'rxjs';
import { ListService } from '../../services/list.service';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';

@Component({
  selector: 'app-rack-details',
  standalone: true,
  imports: [CommonModule, DynamicRackComponent, RouterModule, MatButtonModule, MatIconModule],
  templateUrl: './rack-details.component.html',
  styleUrl: './rack-details.component.scss'
})
export class RackDetailsComponent implements OnInit, OnDestroy {
  rack: any = null;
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
    const rackName = this.route.snapshot.paramMap.get('rackId');
    if (rackName) {
      this.fetchRackDetails(rackName);
    } else {
      this.router.navigate([`${Menu.Rack_Management}/${SubMenu.Racks}`]);
    }
  }

  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

  fetchRackDetails(rackName: string) {
    this.loading = true;
    const sub = this.listService.getDetails('racks', rackName).subscribe({
      next: (res: any) => {
        const data = res?.data;
        this.rack = this.mapRackDetails(data, rackName);
        this.occupiedDevices = this.buildOccupiedDevices(data?.devices);
        if (this.rack?.rack_name) {
          this.titleService.updateTitle(`Rack: ${this.rack.rack_name}`);
        }
        this.loading = false;
      },
      error: (err: any) => {
        console.error('Error fetching rack details:', err);
        this.loading = false;
      }
    });

    this.subscriptions.add(sub);
  }

  private mapRackDetails(data: any, fallbackName: string) {
    if (!data) return null;
    const stats = data.stats || {};
    const utilization = stats.utilization_percent;

    return {
      rack_name: data.name || fallbackName,
      location: data.location?.name,
      building: data.building?.name,
      wing: data.wing?.name,
      floor: data.floor?.name,
      data_centre: data.datacenter?.name,
      status: data.status || 'Unknown',
      width_mm: data.width,
      height_u: data.height,
      device_count: stats.total_devices ?? (data.devices?.length || 0),
      space_utilisation: utilization !== undefined && utilization !== null ? `${utilization}%` : undefined,
      available_space: stats.available_space !== undefined && stats.available_space !== null ? `${stats.available_space}U` : undefined,
      comments: data.description
    };
  }

  private buildOccupiedDevices(devices: any[] = []) {
    return devices
      .filter(d => d && (d.position !== undefined && d.position !== null))
      .map(d => ({
        start: Number(d.position) || 1,
        height: Number(d.space_required) || 1,
        label: d.name,
        status: d.status || 'unknown',
        frontImage: d.front_image || null,
        rearImage: d.rear_image || null
      }));
  }

  getRackUnits(): number {
    return this.rack?.height_u || 42;
  }

  getStatusBadgeClass(): string {
    const status = this.rack?.status;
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

  getOccupied() {
    return this.occupiedDevices;
  }


  onDeviceClick(event: any) {
    // Empty slot → Add Device page
    if (event.empty) {
      const queryParams = {
        rack_name: this.rack?.rack_name,
        position: event.slot,
        location: this.rack?.location,
        building: this.rack?.building,
        wing: this.rack?.wing,
        floor: this.rack?.floor,
        datacentre: this.rack?.data_centre,
        face: this.rack?.viewType === 'back' ? 'back' : 'front' // We might want to pass face too if dynamic rack supported it in event, but for now defaults or whatever
      };

      this.router.navigate([`${Menu.Device_Management}/${SubMenu.Devices}/add`], { queryParams });
      return;
    }

    // Occupied → navigate to device details
    const deviceName = event.label;
    this.router.navigate([`${Menu.Device_Management}/${SubMenu.Devices}`, deviceName]);
  }

}