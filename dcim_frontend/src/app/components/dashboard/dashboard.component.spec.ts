import { ComponentFixture, TestBed } from '@angular/core/testing';

import { DashboardComponent } from './dashboard.component';

describe('DashboardComponent', () => {
  let component: DashboardComponent;
  let fixture: ComponentFixture<DashboardComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DashboardComponent]
    })
      .compileComponents();

    fixture = TestBed.createComponent(DashboardComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });

  it('should calculate global stats correctly', () => {
    const mockLocations = [
      {
        total_buildings: 2,
        total_devices: 10,
        total_racks: 2,
        total_datacenters: 1,
        active_devices: 8,
        inactive_devices: 2,
        available_racks: 1,
        total_rack_units: 100,
        used_rack_units: 50,
        available_rack_units: 50
      },
      {
        total_buildings: 3,
        total_devices: 20,
        total_racks: 4,
        total_datacenters: 1,
        active_devices: 15,
        inactive_devices: 5,
        available_racks: 2,
        total_rack_units: 200,
        used_rack_units: 150,
        available_rack_units: 50
      }
    ];

    component.locations = mockLocations;
    component.calculateGlobalStats();

    expect(component.globalStats).toBeTruthy();
    expect(component.globalStats.total_buildings).toBe(5);
    expect(component.globalStats.total_devices).toBe(30);
    expect(component.globalStats.total_racks).toBe(6);
    expect(component.globalStats.total_datacenters).toBe(2);
    expect(component.globalStats.active_devices).toBe(23);
    expect(component.globalStats.inactive_devices).toBe(7);
    expect(component.globalStats.available_racks).toBe(3);
    expect(component.globalStats.total_rack_units).toBe(300);
    expect(component.globalStats.used_rack_units).toBe(200);
    expect(component.globalStats.available_rack_units).toBe(100);

    // Utilization: 200/300 = 66.666... -> 66.7%
    expect(component.globalStats.utilization_percent).toBe(66.7);
  });
});
